# w45_beta_smoke.ps1 -- drive the PACKAGED beta build and record what it does.
#
# Why this exists: a packaged Shipping build has no MCP bridge and no `exec` UFUNCTIONs
# (Shipping compiles them out), so the editor-side harness (w21_night.ps1) cannot drive it.
# This script launches the archived exe, brings its window forward, presses the menu's
# default row (Enter -- the menu calls SetUserFocus on the selected row, GNMenuWidget.cpp:2650),
# screenshots the frames for an eyes-gate, and then reads the packaged build's OWN log.
#
# Outputs: _staging/w45_<Tag>_packaged.log  and  _staging/w45_<Tag>_*.png

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [int]$NightSeconds = 400,
    [string]$Tag = 'beta0',
    [switch]$ManualPlay,
    [string]$Map = '',
    [string]$DefaultMapOverride = '',
    [switch]$NoDrive
)

$ErrorActionPreference = 'Continue'

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W45Win {
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
    // Held keys matter: SendKeys can only tap, and UE reads an axis as 1 while the key is DOWN.
    // A tap gives a one-frame pulse, which the character controller rounds to no movement at all.
    [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
    // ---- foreground arbitration -----------------------------------------------------------------
    // SetForegroundWindow is REFUSED when the calling process is not already the foreground process
    // (the Windows foreground lock). A background PowerShell therefore cannot raise the game by
    // asking nicely -- and the refusal is silent, so the keys go to whatever window IS in front.
    // SetWindowPos(TOPMOST) changes z-order without needing foreground rights, and AttachThreadInput
    // borrows the foreground thread's input queue so SetForegroundWindow is honoured.
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, IntPtr ProcessId);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);
    [DllImport("user32.dll", SetLastError = true)] public static extern int GetWindowTextLength(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int X, int Y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, int dx, int dy, uint dwData, UIntPtr dwExtraInfo);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr hWnd, ref POINT lpPoint);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr hWnd);
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
}
"@

$VK = @{ W = 0x57; A = 0x41; S = 0x53; D = 0x44; SHIFT = 0xA0; F = 0x46; Q = 0x51; CTRL = 0xA2 }

$HWND_TOPMOST   = [IntPtr](-1)
$HWND_NOTOPMOST = [IntPtr](-2)
$HWND_TOP       = [IntPtr]::Zero
$SWP_NOSIZE = 0x0001
$SWP_NOMOVE = 0x0002

# Raise the game window and PROVE it owns the foreground. Returns $true only when
# GetForegroundWindow() is the handle we were given -- i.e. when a keystroke would actually reach
# the game. Callers must refuse to type when this returns $false; typing blind is how the beta0
# run scrolled the user's browser page with the driver's space bar.
#
# ⛔ MEASURED on this desktop (_staging/w45_fg_probe.ps1): SetForegroundWindow is REFUSED from a
# background process and so is SetWindowPos(TOPMOST)+SetForegroundWindow -- the foreground stayed
# on Firefox through both. What works is ShowWindow(SW_MINIMIZE) then ShowWindow(SW_RESTORE):
# restoring a window ACTIVATES it, and that activation is honoured. AttachThreadInput is kept as a
# second attempt because it is the documented route, but it is not the one that won here.
function Activate([IntPtr]$h) {
    # Gentle path first: with nothing covering the desktop, a plain SetForegroundWindow is enough
    # and it does not disturb the window. The minimize/restore hammer below is a FALLBACK, not the
    # default -- doing it on every screenshot resets the render target for no reason.
    [void][W45Win]::SetForegroundWindow($h)
    Start-Sleep -Milliseconds 200
    if ([W45Win]::GetForegroundWindow() -eq $h) { return $true }
    for ($attempt = 0; $attempt -lt 3; $attempt++) {
        [void][W45Win]::ShowWindow($h, 6)                                                  # SW_MINIMIZE
        Start-Sleep -Milliseconds 400
        [void][W45Win]::ShowWindow($h, 9)                                                  # SW_RESTORE
        [void][W45Win]::SetWindowPos($h, $HWND_TOPMOST, 0, 0, 0, 0, ($SWP_NOMOVE -bor $SWP_NOSIZE))
        Start-Sleep -Milliseconds 300
        if ([W45Win]::GetForegroundWindow() -eq $h) { return $true }
        $fg = [W45Win]::GetForegroundWindow()
        $fgThread = [W45Win]::GetWindowThreadProcessId($fg, [IntPtr]::Zero)
        $meThread = [W45Win]::GetCurrentThreadId()
        if ($fgThread -ne 0 -and $fgThread -ne $meThread) {
            [void][W45Win]::AttachThreadInput($meThread, $fgThread, $true)
            [void][W45Win]::SetForegroundWindow($h)
            [void][W45Win]::AttachThreadInput($meThread, $fgThread, $false)
            Start-Sleep -Milliseconds 250
            if ([W45Win]::GetForegroundWindow() -eq $h) { return $true }
        }
    }
    return $false
}

function Hold([int[]]$Keys, [int]$Seconds) {
    foreach ($k in $Keys) { [W45Win]::keybd_event([byte]$k, 0, 0, [UIntPtr]::Zero) }
    Start-Sleep -Seconds $Seconds
    foreach ($k in $Keys) { [W45Win]::keybd_event([byte]$k, 0, 2, [UIntPtr]::Zero) }
}

# --- the desktop belongs to the operator ------------------------------------------------------
# A maximized browser covers the whole 1920x1080 screen, so a windowed game sits BEHIND it. That
# single fact produced every false reading in this session: WindowFromPoint at the Играть row
# returned MozillaWindowClass, so clicks went to the browser; captures showed whichever part of the
# game happened to peek through; and the "hover works, clicks do not" signature was the browser
# receiving the press. The game cannot be driven while another window owns the desktop, so the
# browser is minimised for the run and restored afterwards -- minimizing a maximized window
# restores to maximized and closes nothing.
$script:minimisedBrowsers = @()

function Hide-Browsers {
    $script:minimisedBrowsers = @()
    foreach ($b in @(Get-Process firefox -ErrorAction SilentlyContinue)) {
        if ($b.MainWindowHandle -eq [IntPtr]::Zero) { continue }
        if ([W45Win]::IsIconic($b.MainWindowHandle)) { continue }
        [void][W45Win]::ShowWindow($b.MainWindowHandle, 6)   # SW_MINIMIZE
        $script:minimisedBrowsers += $b.MainWindowHandle
    }
    if ($script:minimisedBrowsers.Count -gt 0) {
        Write-Output "minimised $($script:minimisedBrowsers.Count) browser window(s) so the game owns the desktop"
        Start-Sleep -Milliseconds 800
    } else {
        Write-Output 'no visible browser window to minimise'
    }
}

function Restore-Browsers {
    # MUST run on every exit path, including the aborts. A smoke test that leaves the operator's
    # browser minimised is a worse outcome than a failed smoke test.
    foreach ($wnd in $script:minimisedBrowsers) {
        [void][W45Win]::ShowWindow($wnd, 9)                  # SW_RESTORE
        Write-Output ("restored browser window 0x{0:X} iconic={1}" -f [int64]$wnd, [W45Win]::IsIconic($wnd))
    }
    $script:minimisedBrowsers = @()
}

# Move the window to a known place on the PRIMARY monitor before any input.
#
# MEASURED: this desktop has TWO monitors -- primary 0..1920 and a second at 1920..3840, virtual
# desktop 3840x1080. GetSystemMetrics(SM_CXSCREEN) reports only the primary, so a window that
# Windows placed on the second monitor at x~2254 looked "on screen" to GetWindowRect and completely
# defeated every click: SetCursorPos aimed at client coords + that origin produced x>2660, the
# cursor did not land there, and the press went nowhere near the row. Pinning the window makes the
# coordinate space predictable instead of inferred.
function Place-Window([IntPtr]$h) {
    [void][W45Win]::SetWindowPos($h, $HWND_TOP, 40, 40, 0, 0, ($SWP_NOSIZE))
    Start-Sleep -Milliseconds 350
    $o = New-Object W45Win+POINT
    $o.X = 0; $o.Y = 0
    [void][W45Win]::ClientToScreen($h, [ref]$o)
    Write-Output "window pinned to (40,40); client origin=($($o.X),$($o.Y))"
    return $o
}

# Click a point given in CLIENT coordinates. ClientToScreen is used rather than adding the window
# rect origin, because the rect includes the title bar (31 px here) and the border (8 px) -- mixing
# the two is what put a click 31 px low on the first attempt.
function Click-Client([IntPtr]$h, [int]$X, [int]$Y) {    $o = New-Object W45Win+POINT
    $o.X = 0; $o.Y = 0
    if (-not [W45Win]::ClientToScreen($h, [ref]$o)) { Write-Output 'CLICK FAILED: ClientToScreen'; return $false }
    $sx = $o.X + $X; $sy = $o.Y + $Y
    [void][W45Win]::SetCursorPos($sx, $sy)
    Start-Sleep -Milliseconds 250
    [W45Win]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)   # LEFTDOWN
    Start-Sleep -Milliseconds 120
    [W45Win]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)   # LEFTUP
    Write-Output "clicked client ($X,$Y) -> screen ($sx,$sy)"
    return $true
}

$log = "E:\GNight\_staging\w45_${Tag}_packaged.log"
$shots = "E:\GNight\_staging\w45_${Tag}"

function Shot([IntPtr]$h, [string]$Name) {
    # A screen-region grab of a window that is NOT in front photographs whatever is in front. That
    # is not a missing frame, it is a wrong one -- the beta0 run produced a CurseForge page labelled
    # "gameplay". Refuse to capture unless the game owns the foreground.
    if (-not (Activate $h)) {
        Write-Output "SHOT SKIPPED '$Name': game window could not be foregrounded (would capture another window)"
        return $null
    }
    try {
        $r = New-Object W45Win+RECT
        if (-not [W45Win]::GetWindowRect($h, [ref]$r)) { return $null }
        $w = $r.Right - $r.Left; $hh = $r.Bottom - $r.Top
        if ($w -le 0 -or $hh -le 0) { return $null }
        $bmp = New-Object System.Drawing.Bitmap $w, $hh
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bmp.Size)
        $path = "$shots`_$Name.png"
        $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
        $g.Dispose(); $bmp.Dispose()
        return $path
    } catch { return $null }
}

function LogCount([string]$Pattern) {
    if (-not (Test-Path $log)) { return -1 }
    try {
        $fs = [System.IO.File]::Open($log, 'Open', 'Read', 'ReadWrite')
        try {
            $sr = New-Object System.IO.StreamReader($fs)
            $txt = $sr.ReadToEnd()
        } finally { $fs.Dispose() }
        return ([regex]::Matches($txt, $Pattern)).Count
    } catch { return -2 }
}

# ⛔ NOT `Get-Process GrandpaNight`. The packaged executable is GrandpaNight-Win64-Shipping.exe and
# Get-Process matches the process name exactly, so the short name finds nothing -- leaving the
# previous run alive, which means two windows, one MainWindowHandle, and input going to the wrong one.
Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
Start-Sleep -Seconds 2
Remove-Item $log -ErrorAction SilentlyContinue
Hide-Browsers

# ⛔ NO -log / -abslog here. A Shipping build compiles logging out (Build.h:323), so they
# produce no file -- but -log ALSO makes the engine allocate a console window, and that console
# becomes the process's MainWindowHandle. Two things then break at once, and they break silently:
#   * SetForegroundWindow targets the console, so every keybd_event lands there and the game
#     receives no input at all (the console filled with typed text while the night ran untouched);
#   * Shot() captures the console's rect, so the "gameplay" frames are a black console with the
#     game window hidden behind it -- which reads exactly like a game that renders nothing.
# Measured on the beta0 run: t120 and t240 came out byte-identical (SHA 1C9601425FD00E4D).
$argList = @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash')
# A packaged Shipping build CANNOT be rotated with a map URL on the command line:
# UGameInstance::StartGameInstance blanks the command line in shipping builds
# (GameInstance.cpp:642-645, gated on UE_ALLOW_MAP_OVERRIDE_IN_SHIPPING), so GetMapOverrideName
# never sees it and GameDefaultMap always wins. The working lever is the user config layer that a
# packaged game reads from <Project>/Saved/Config/<Platform>/Engine.ini.
if ($Map) {
    Write-Output "WARNING: -Map is ignored by a shipping build (GameInstance.cpp:642-645). Use -DefaultMapOverride."
}
$overrideIni = Join-Path (Split-Path $Exe -Parent) '..\..\Saved\Config\Windows\Engine.ini'
$overrideIni = [System.IO.Path]::GetFullPath($overrideIni)
if ($DefaultMapOverride) {
    $dir = Split-Path $overrideIni -Parent
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    @(
        '; written by w45_beta_smoke.ps1 for a map-rotation smoke test; delete after the run'
        '[/Script/EngineSettings.GameMapsSettings]'
        "GameDefaultMap=/Game/GrandpaNight/Maps/$DefaultMapOverride.$DefaultMapOverride"
    ) | Set-Content -Path $overrideIni -Encoding ASCII
    Write-Output "default map override: $DefaultMapOverride -> $overrideIni"
}
"launch: $Exe $($argList -join ' ')" | Write-Output
$p = Start-Process -FilePath $Exe -ArgumentList $argList -PassThru

# --- 1. wait for a real window ------------------------------------------------------------
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 180; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output "EXITED_EARLY code=$($p.ExitCode) after ${i}s"; break }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}
if ($h -eq [IntPtr]::Zero -and $p.HasExited) {
    Write-Output '=== log tail ==='
    Get-Content $log -Tail 60 -ErrorAction SilentlyContinue
    Restore-Browsers
    exit 2
}
Write-Output "window handle=$h (waited ${i}s) title='$($p.MainWindowTitle)'"
# Assert the handle is the GAME window, not a console or a splash. A wrong handle does not fail
# loudly: it silently sends every keystroke to another window and screenshots another window's
# pixels, which is how a healthy night was reported as a black screen.
if ($p.MainWindowTitle -notlike '*NightWithGrandpa*') {
    Write-Output "WARNING: main window title is not the game window -- input and captures may be misdirected"
}
# The foreground must be won, not requested. If it cannot be won, this run cannot send input and
# must say so instead of typing into the operator's desktop.
if (-not (Activate $h)) {
    Write-Output 'ABORT: could not foreground the game window; refusing to send input to an unknown window'
    if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
    Restore-Browsers
    exit 4
}
Write-Output "foreground acquired: $([W45Win]::GetForegroundWindow() -eq $h)"
# Pin the window before measuring anything against it: on this desktop the game can come up on the
# SECOND monitor (1920..3840), and every client-coordinate click then lands off the primary screen.
$null = Place-Window $h
Start-Sleep -Seconds 8

$menuShot = Shot $h 'menu'
Write-Output "menu screenshot: $menuShot"

# --- 2. start the night --------------------------------------------------------------------
# MEASURED: ENTER does nothing in the packaged build even with a clear desktop and a confirmed
# foreground -- w45_beta0v2_gameplay.png is still the menu after ENTER, and DOWN does not move the
# selection either. The row is a UButton, and Slate activates a focused button from the keyboard
# only when the BUTTON has keyboard focus; ApplyInputMode gives focus to the menu root
# (GNMenuSystem.cpp:1335-1355) and the row is given USER focus (GNMenuWidget.cpp:2650), which is
# gamepad navigation, not keyboard activation. So the click is the activation path this build has.
# «Играть» sits at client y 139..169 (label at 152): the captured frame includes a 31 px title bar,
# so image_y - 31 = client_y.
if (-not $ManualPlay) {
    if (Activate $h) {
        [void](Click-Client $h 400 152)
        Start-Sleep -Seconds 4
        $afterClick = Shot $h 'after_click'
        Write-Output "after-click screenshot: $afterClick"
    } else {
        Write-Output 'INPUT BLOCKED: play click not sent -- the game window is not foreground'
    }
}

# --- 3. watch for the level to load, then let the night run --------------------------------
# ⛔ A Shipping build writes NO log at all: Build.h:323 compiles logging out
# (NO_LOGGING = !USE_LOGGING_IN_SHIPPING), and the flag that would restore it cannot link here
# (see the comment in GrandpaNight.Target.cs). So $levelSeen can never come from the log. If no
# log file exists ~20 s after ENTER, fall back to a fixed drive schedule and let the screenshots
# carry the evidence.
$deadline = (Get-Date).AddSeconds($NightSeconds + 120)
$levelSeen = $false
$retries = 0
$elapsed = 0
$screenshotMode = $false
while ((Get-Date) -lt $deadline -and -not $p.HasExited) {
    Start-Sleep -Seconds 10
    $elapsed += 10
    if (-not $levelSeen) {
        # The night is ALREADY RUNNING when the packaged game boots: GameMode::BeginPlay spawns the
        # character and threat, then presents the front end and calls SetNightAlreadyStarted(true)
        # (GrandpaNightGameMode.cpp:718-723). Play therefore RESUMES rather than travelling, and the
        # world is paused behind the menu. The marker for "the player is in the night" is the resume
        # line, not a map load -- a map-load test would pass on the menu screen.
        $loads = LogCount 'menu play RESUMED|menu play level=|OnNightSurvived'
        if ($loads -gt 0) {
            $levelSeen = $true
            Write-Output "night active: resume/survive lines=$loads at ${elapsed}s"
            $null = Shot $h 'gameplay'
        }
        elseif ($elapsed -ge 20 -and -not (Test-Path $log)) {
            $screenshotMode = $true
            $levelSeen = $true
            Write-Output "no log file at ${elapsed}s -- shipping compiles logging out; driving on a fixed schedule"
            $null = Shot $h 'gameplay'
        }
    }
    if ($levelSeen -and $elapsed % 120 -eq 0) {
        $null = Shot $h "t$elapsed"
    }

    if ($levelSeen -and -not $NoDrive) {
        # DRIVE THE PLAYER. The PIE nights logged `stamina=0.00/6.00` because nobody pressed a key,
        # and the escalation ladder is loudness-gated: Stalk and Charge are promoted from noise the
        # PLAYER makes (GNThreat.cpp:1787-1788), and the only two ReportNoiseEvent sites in the
        # module are player actions. A packaged night with a motionless pawn therefore proves the
        # world loads, not that the AI works. Walk, sprint, flash and peek on a fixed cadence.
        if (Activate $h) {
            switch ($elapsed % 120) {
                20 { Hold -Keys @($VK.W) -Seconds 6; Write-Output "drive ${elapsed}s: walk W 6s" }
                40 { Hold -Keys @($VK.F) -Seconds 1; Write-Output "drive ${elapsed}s: flashlight" }
                60 { Hold -Keys @($VK.SHIFT, $VK.W) -Seconds 5; Write-Output "drive ${elapsed}s: sprint W 5s" }
                90 { Hold -Keys @($VK.Q) -Seconds 1; Write-Output "drive ${elapsed}s: peek" }
            }
        } else {
            Write-Output "drive ${elapsed}s: SKIPPED -- game window is not foreground"
        }
    }
    if (-not $levelSeen -and $elapsed -ge 90 -and $retries -lt 2) {
        # The click may have missed; retry twice, then stop trying. The counter matters: resetting
        # $elapsed here (the first version of this script did) keeps the -ge 90 test true and turns
        # the retry into an infinite loop that spams exceptions every iteration.
        # This used to send a space bar, which was measured to do nothing -- the row responds to a
        # click, so a retry is another click on the same row.
        $retries++
        if (Activate $h) {
            [void](Click-Client $h 400 152)
            Write-Output "retry play click $retries/2 at ${elapsed}s"
        } else {
            Write-Output "retry $retries/2 SKIPPED at ${elapsed}s -- game window is not foreground"
        }
    }
}

# Record survival explicitly. "The loop ended" means nothing on its own: it ends either at the
# deadline or the moment the process dies, and a final screenshot of a dead window is a black
# frame that looks exactly like a dark scene.
$alive = -not $p.HasExited
$exitCode = if ($p.HasExited) { $p.ExitCode } else { $null }
$cpuSec = if ($alive) { [math]::Round($p.CPU) } else { $null }
Write-Output "process at end: alive=$alive elapsed_s=$elapsed exit_code=$exitCode cpu_s=$cpuSec"
$final = Shot $h 'final'
Write-Output "final screenshot: $final"
# Hand the desktop back: the run raised the game to TOPMOST to make captures deterministic.
if (-not $p.HasExited) {
    [void][W45Win]::SetWindowPos($h, $HWND_NOTOPMOST, 0, 0, 0, 0, ($SWP_NOMOVE -bor $SWP_NOSIZE))
}
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Start-Sleep -Seconds 3
# Hand the desktop back BEFORE anything else: the Shipping build writes no log, so the very next
# branch exits 3, and an exit that skips this leaves the operator's browser minimised.
Restore-Browsers

# Remove the map-rotation override so it cannot leak into the next run.
if ($DefaultMapOverride -and (Test-Path $overrideIni)) {
    Remove-Item $overrideIni -Force -ErrorAction SilentlyContinue
    Write-Output "default map override removed: $overrideIni"
}

# --- 4. verdict from the packaged build's own log -----------------------------------------
Write-Output ''
Write-Output "=== packaged log: $log ==="
if (-not (Test-Path $log)) { Write-Output 'NO LOG WRITTEN'; exit 3 }
$lines = [System.IO.File]::ReadAllLines($log)
Write-Output "lines=$($lines.Count)"
$checks = [ordered]@{
    'map load (LogPlayLevel/LoadMap)' = 'LogPlayLevel|Loading map|LoadMap'
    'night survived (OnNightSurvived)' = 'OnNightSurvived'
    'playerstart SELECTED' = 'playerstart SELECTED'
    'chase start/end' = 'chase (start|end)'
    'voice played' = 'voice=.*played=1'
    'threat anim play' = 'threat anim play'
    'cutscene endpoint' = 'cutscene endpoint'
    'CRITICAL engine errors' = 'LogPlayLevel: Error|Fatal error|Assertion failed'
    'missing assets / failed loads' = 'Failed to load|Missing .*asset|Unknown .* asset|CDO .* not found'
    'cloth non-finite (:988)' = 'Failed to write back clothing simulation data'
    'shipping console/exec refusals' = 'Exec commands are disabled|console command'
}
foreach ($k in $checks.Keys) {
    $n = ([regex]::Matches(($lines -join "`n"), $checks[$k])).Count
    "{0,-38} {1}" -f $k, $n
}
Write-Output ''
Write-Output '--- first 8 ERROR/FATAL lines (if any) ---'
$bad = $lines | Where-Object { $_ -match 'Fatal error|Assertion failed|LogPlayLevel: Error' } | Select-Object -First 8
if ($bad) { $bad } else { Write-Output '(none)' }
Write-Output ''
Write-Output '--- last 12 lines ---'
$lines | Select-Object -Last 12
