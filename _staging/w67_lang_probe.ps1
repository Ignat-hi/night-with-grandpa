# SETTLE THE ENGLISH-MENU-COPY QUESTION IN A COOKED BUILD (gap audit 2026-10-26 section 4 item 9).
#
# THE HYPOTHESIS, AND WHY IT CANNOT BE ANSWERED IN THE EDITOR
# -------------------------------------------------------------
# UEnum::GetDisplayNameTextByValue reads UMETA(DisplayName) only #if WITH_EDITOR
# (Enum.cpp:880-900) and otherwise returns the raw entry name (:907). AT THE TIME THIS PROBE WAS
# WRITTEN, every action label on the main and pause pages took its English half from exactly
# that call (GNMenuWidget.cpp, the pre-2026-11-01 fall-through - the pointers once cited here,
# :643-644 and :690-693, no longer name it), and every green test runs in the editor.
# So the prediction is a specific string, not a vibe:
#
#     OpenSettings  ->  "OpenSettings"     (not "Open Settings")
#     DisplayMode   ->  "DisplayMode"      (not "Display Mode")
#
# Single-word members (Play, Quit, Back, Resume) have entry name == display name and prove
# nothing either way. The discriminator is a MEMBER WITH TWO WORDS.
#
# WHAT CHANGED AFTER THIS PROBE RAN (2026-11-01, commit 510e26c)
# -------------------------------------------------------------
# The prediction was CONFIRMED in the cooked build, and the PRODUCT was fixed rather than the
# probe. The English half is now AUTHORED per member in GNMenuEnglishLabel
# (GNMenuWidget.cpp:733 Action, :753 SettingKind, :782 ScalarKind, :796 Blocker; options at
# :1034), and every string in it reproduces that enum's own UMETA(DisplayName) - a cook cannot
# read UMETA text, so the table restores the editor's labels to the package.
#
# This probe still earns its keep: it is now the REGRESSION gate. It must print, from a cooked
# build, the same English the editor shows. Section 9.4 of
# Research\w68_english_menu_receipt_2026-11-01.md is that run.
#
# THE INSTRUMENT IS THE INI, NOT THE KEYBOARD
# ------------------------------------------
# UGNVoiceSubsystem::Initialize reads Saved\GNVoice.ini [Audio] Language at :249-254, and that
# is the same file SetLanguage writes at :284-286. So a pre-written ini selects the language at
# launch with no synthesized keystrokes and no console: fewer moving parts than gn.voice.lang.
#
# TWO RUNS, SAME ARCHIVE, SAME INSTRUMENT: en then ru. The ru frame is the control that shows
# the same rows under the same lighting, so a label that changes is the MECHANISM and not the
# renderer. The log line menu page=... lang=N title=... is the product own claim about which
# language it thinks it is in; the pixels then answer whether the labels followed.
#
# Read every label from the pixel, never from the log: nothing logs row text.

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

function Shot([IntPtr]$h, [string]$name) { return [W58D]::Capture($h, "$SW\w67_$Tag`_$name.png") }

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

# =============================================================================================
# THE EXPERIMENT
# =============================================================================================
$ini = Join-Path $proj 'Saved\GNVoice.ini'
$summary = @()

Hide-Browsers
foreach ($lang in @('en', 'ru')) {

    $dir = Split-Path $ini -Parent
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    Set-Content -Path $ini -Value @('[Audio]', "Language=$lang") -Encoding ASCII
    Write-Host ''
    Write-Host ("=== RUN lang={0}" -f $lang)
    Write-Host ("    ini {0}: [{1}]" -f $ini, ((Get-Content $ini) -join ' '))

    Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
    Start-Sleep -Seconds 2

    $p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
    [W58D]::PidWanted = [uint32]$p.Id

    $h = [IntPtr]::Zero
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep -Seconds 1
        $p.Refresh()
        if ($p.HasExited) { throw "EXITED_EARLY lang=$lang code=$($p.ExitCode)" }
        if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
    }
    if ($h -eq [IntPtr]::Zero) {
        for ($k = 0; $k -lt 60; $k++) {
            $cand = [W58D]::FindGameWindow()
            if ($cand -ne [IntPtr]::Zero) { $h = $cand; break }
            Start-Sleep -Seconds 1
        }
    }
    if ($h -eq [IntPtr]::Zero) { throw "no game window lang=$lang" }

    Start-Sleep -Seconds 14

    $fg = $false
    for ($f = 0; $f -lt 10; $f++) {
        $fg = Get-Foreground $h
        if ($fg) { break }
        Start-Sleep -Milliseconds 700
    }
    $ci = Get-ClientInfo $h
    Write-Host ("    foreground={0} client=({1},{2})" -f $fg, $ci.X, $ci.Y)
    if (-not $fg) { throw "lang=${lang}: the window never took the foreground, so nothing below would mean anything" }

    $menu = Shot $h "menu_$lang"
    Write-Host ("    front-end shot: {0}" -f $menu)

    $page = Find-LogLine (Read-LogLines) 'menu page='
    Write-Host ("    log page : {0}" -f $page)
    $voice = Find-LogLine (Read-LogLines) 'voice lang'
    Write-Host ("    log voice: {0}" -f $voice)

    # --- locate the rows by hover, so the Settings click is aimed, not guessed -----------------
    [void][W58D]::SetCursorPos(20, 20)
    Start-Sleep -Milliseconds 600
    $n1 = Shot $h 'noise1'
    Start-Sleep -Milliseconds 400
    $n2 = Shot $h 'noise2'
    $noise = [W58D]::Diff($n1, $n2, 40, 1250, 90, 340)
    $bar = [Math]::Max(4000, $noise * 3)
    Write-Host ("    live noise floor over the row band = {0} px; a hover must beat {1} px" -f $noise, $bar)

    $ref = $n2
    $hits = @()
    for ($yy = 100; $yy -le 340; $yy += 6) {
        [void][W58D]::SetCursorPos(20, 20)
        Start-Sleep -Milliseconds 110
        $placed = Place-OnRow $h 400 $yy $ci.X $ci.Y
        if (-not $placed) { continue }
        $img = Shot $h "map_y$yy"
        $px = [W58D]::Diff($ref, $img, 40, 1250, 90, 340)
        if ($px -gt $bar) { $hits += [int]$yy; Write-Host ("    y={0}: repaint={1} px  <- hover" -f $yy, $px) }
    }
    $starts = @()
    for ($i = 0; $i -lt $hits.Count; $i++) {
        if ($i -eq 0 -or ($hits[$i] - $hits[$i - 1]) -gt 6) { $starts += [int]$hits[$i] }
    }
    Write-Host ("    row bands begin at: {0}" -f ($starts -join ', '))

    $settingsShot = ''
    if ($starts.Count -lt 2) {
        Write-Host '    fewer than two rows responded to hover -- the Settings click is skipped rather than guessed'
    }
    else {
        $r2 = [int]$starts[1]
        Write-Host ("    row 2 (Settings) band starts at y={0}; clicking it" -f $r2)
        $clicked = Click-Row $h $ci.X $ci.Y @(($r2 + 4), ($r2 + 8), ($r2 + 2), ($r2 + 12)) 340 $bar 'settings'
        Write-Host ("    Click-Row -> y={0}" -f $clicked)
        Start-Sleep -Seconds 3
        $settingsShot = Shot $h "settings_$lang"
        $lines = Read-LogLines
        Write-Host ("    log after click: {0}" -f (Find-LogLine $lines 'menu page='))
        Write-Host ("    settings shot: {0}" -f $settingsShot)
    }

    $summary += [string]::Format('{0}: ini ok, page="{1}"', $lang, $page)

    $p.Refresh()
    if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
    Start-Sleep -Seconds 3
}

# Leave the archive as it was shipped: the ini was this probe's instrument, not game state.
if (Test-Path $ini) { Remove-Item $ini -Force }
Write-Host ''
Write-Host ('ini removed: ' + (-not (Test-Path $ini)))
Write-Host 'SUMMARY'
foreach ($s in $summary) { Write-Host ('  ' + $s) }
Write-Host 'PROBE_EXIT=0'
