# packaged_smoke.ps1 -- W8b section 4: launch an archived packaged exe, observe it, kill it.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.
#
# WHAT THIS IS FOR
#   _staging/roadmap/w8b_release_build_brief.md section 4 needs one bounded, honest
#   packaged-exe smoke: launch the archived exe, confirm the main menu renders, play one
#   night to a terminal outcome where the build can report one, screenshot, kill the tree.
#   Every line it prints is a CHECK with the value it actually measured.
#
# WHAT IT CAN SEE, AND WHAT IT CANNOT -- measured, not assumed
#   * A SHIPPING build compiles logging out (Build.h: NO_LOGGING = !USE_LOGGING_IN_SHIPPING;
#     Source/GrandpaNight.Target.cs carries the link failure that makes bUseLoggingInShipping
#     unusable in this project). -abslog is a no-op there, so the only evidence is the window
#     and the screenshots. The harness probes for the log for LogGraceSeconds, RECORDS its
#     absence, and continues on window detection -- it never waits for a log that cannot exist.
#   * A DEVELOPMENT build does write a log, either at -abslog=<path> or at the packaged
#     default <archive>/Windows/NightWithGrandpa/Saved/Logs/NightWithGrandpa.log. Both are
#     probed. The default is only adopted if it CHANGED since the pre-run length, because a
#     stale log in the archive would otherwise report yesterday's menu line as today's.
#   * -ExecCmds is compiled out of Shipping: UEngine::Init wraps the ExecCmds queue in
#     #if !(UE_BUILD_SHIPPING) (E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Private\
#     UnrealEngine.cpp:2551). In a Development package it still runs, and the project ships
#     the sanctioned unattended affordance `gn.night.autoplay` (GNMenuSystem.cpp:3256: "the
#     same call the menu's Play row makes ... sets no game state and forges no outcome").
#     The harness passes it by default; -NoExecCmds omits it. This is a no-input night
#     start, which is strictly safer than a synthesized click.
#   * Do NOT pass -log. Measured in _staging/w45_beta_smoke.ps1: -log makes the engine
#     allocate a console window that becomes the process MainWindowHandle, so every screen
#     grab captures the console and the game renders behind it -- it reads exactly like a
#     game that renders nothing. -abslog does not allocate a console; -log does.
#   * The Development archive opens a TCP control listener on 1985 (Unreal Insights), and
#     the first launch can put a Windows Firewall prompt in front of the desktop. The
#     harness sends input only after GetForegroundWindow() == the game hwnd has been
#     PROVEN; otherwise it records INPUT_BLOCKED and does not type blind (w45 measured a
#     blind driver scrolling the operator's browser with the game's space bar).
#   * A window-region grab of a window that is NOT in the foreground photographs whatever
#     is in front (w45). So CopyFromScreen is used only when the foreground was won; the
#     fallback is PrintWindow(PW_RENDERFULLCONTENT), which asks the window to render
#     itself and was proven on this game's menu in w73. Every shot records which method
#     produced it.
#   * The archive may be launched through the small root stub (Windows/GrandpaNight.exe),
#     which spawns the real binary and may exit first. Liveness and the kill therefore use
#     the whole PID TREE, recomputed from the started PID, never $process.HasExited alone.
#   * Kill is by EXACT PID (taskkill /PID <root> /T /F, then Stop-Process -Id for every
#     recorded tree PID still alive). Never by name wildcard: a `*Grandpa*` filter once
#     matched an unrelated process and the lesson is in the repo.
#
# EXIT CODES
#   0  PASS        a menu-line or an outcome-line was observed in a log (or -DryRun finished)
#   1  NO_EVIDENCE the run ended (deadline, early exit) with no marker observed
#   2  NO_WINDOW   the exe never produced a window
#   3  USAGE       the exe path is missing, or the capture stack failed to load
#
# USAGE
#   pwsh -NoProfile -File E:\GNight\_staging\roadmap\packaged_smoke.ps1 `
#        -Exe <archive>\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight-Win64-Shipping.exe
#   ... -DryRun                validate paths and the capture stack, launch nothing
#   ... -ClickPlay             ALSO click the Play row (Shipping builds cannot run -ExecCmds;
#                              coordinates default to the w45-measured client (400,152) and
#                              are overridable with -PlayClientX/-PlayClientY)
#   ... -NoExecCmds            do not pass -ExecCmds=gn.night.autoplay
#
# OUTCOME line (last line; grep this):
#   OUTCOME=PASS log_found=1 menu=1 outcome=1 shot=<png> elapsed_s=... window=1 early_exit=0

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Log = 'E:\GNight\_staging\roadmap\packaged_smoke.log',
    [int]$TimeoutSeconds = 900,
    [int]$LogGraceSeconds = 20,
    [int]$MenuSettleSeconds = 12,
    # ONE engine exec string. Multiple commands are COMMA-separated; a semicolon is
    # MEASURED WRONG in this project (_staging/run_level_pie.ps1:117-121: `;` arrived as
    # one command line and nothing ran; `,` is the form that works).
    [string]$ExecCmds = 'gn.night.autoplay',
    [switch]$NoExecCmds,
    [switch]$ClickPlay,
    [int]$PlayClientX = 400,
    [int]$PlayClientY = 152,
    [string]$Tag = 'run',
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$ShotsDir = 'E:\GNight\_staging\roadmap\shots'

# ---------------------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------------------

function Resolve-AbsPath {
    param([string]$Path)
    if ([System.IO.Path]::IsPathRooted($Path)) {
        return [System.IO.Path]::GetFullPath($Path)
    }
    return [System.IO.Path]::GetFullPath((Join-Path (Get-Location).Path $Path))
}

function Probe {
    param([string]$Name, $Value)
    # Top-level calls only. Helper functions return objects; they never Probe, so their
    # return value cannot be polluted by a diagnostic string on the same pipeline.
    Write-Output ('CHECK {0}={1}' -f $Name, $Value)
}

function Get-TreePids {
    param([int]$RootPid)
    $list = New-Object System.Collections.Generic.List[int]
    $list.Add($RootPid)
    try {
        $all = @(Get-CimInstance Win32_Process -Property ProcessId, ParentProcessId -ErrorAction Stop)
        $changed = $true
        while ($changed) {
            $changed = $false
            foreach ($proc in $all) {
                if (($list -contains [int]$proc.ParentProcessId) -and
                    (-not ($list -contains [int]$proc.ProcessId))) {
                    $list.Add([int]$proc.ProcessId)
                    $changed = $true
                }
            }
        }
    } catch {
        # A WMI hiccup leaves only the root in the tree; the kill below still targets
        # exact PIDs and never falls back to a name wildcard.
    }
    return $list.ToArray()
}

function Read-LogText {
    # Reads a log the engine may be holding open. The engine opens -abslog with a share
    # mode that refuses a naive ReadAllLines while it lives, so open with ReadWrite share.
    # SkipBytes lets a pre-existing default log be scanned from its pre-run length only.
    param([string]$Path, [long]$SkipBytes = 0)
    $fs = $null
    try {
        $fs = [System.IO.File]::Open($Path,
            [System.IO.FileMode]::Open,
            [System.IO.FileAccess]::Read,
            [System.IO.FileShare]::ReadWrite)
        $len = $fs.Length
        if ($SkipBytes -gt 0) {
            if ($SkipBytes -gt $len) {
                # Shorter than the pre-run length: the engine rotated/recreated the file
                # this run. Scan the new file from the start; skipping would read nothing
                # and report "no menu line" for a log that is full of them.
                $SkipBytes = 0
            } elseif ($SkipBytes -eq $len) {
                return ''
            }
            if ($SkipBytes -gt 0) { [void]$fs.Seek($SkipBytes, [System.IO.SeekOrigin]::Begin) }
        }
        $sr = New-Object System.IO.StreamReader($fs, [System.Text.Encoding]::UTF8, $true)
        try { return $sr.ReadToEnd() } finally { $sr.Dispose() }
    } catch {
        return $null
    } finally {
        if ($fs) { try { $fs.Dispose() } catch { } }
    }
}

function Count-Marker {
    param([string]$Text, [string]$Pattern)
    if ($null -eq $Text -or $Text.Length -eq 0) { return 0 }
    return [regex]::Matches($Text, $Pattern).Count
}

# ---------------------------------------------------------------------------------------
# Capture stack (measured forms copied from w45/w73, both proven on this game)
# ---------------------------------------------------------------------------------------

Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms

if (-not ('PSmokeWin' -as [type])) {
    # Pure Win32: no System.Drawing reference at all. Under pwsh 7.6 the compiler cannot
    # resolve System.Drawing.Common's forwarded types (CS1069, then CS0012 for
    # System.Private.Windows.Core) when it is passed via -ReferencedAssemblies, while the
    # PowerShell-side [System.Drawing.Bitmap] path works at runtime (probed: an 8x8
    # CopyFromScreen PNG saved and was re-read). So the bitmap work lives in
    # Save-WindowShot below and this class owns only user32/kernel32.
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Text;

public class PSmokeWin {
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    public delegate bool EnumWindowsProc(IntPtr h, IntPtr l);

    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, IntPtr l);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern bool IsWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern int GetWindowTextLength(IntPtr h);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    // kernel32 Sleep rather than System.Threading.Thread.Sleep: under pwsh 7, Add-Type
    // with -ReferencedAssemblies System.Drawing does NOT carry System.Threading, and the
    // compile fails CS0234 before the harness can run. Measured this session.
    [DllImport("kernel32.dll")] public static extern void Sleep(uint ms);

    public static string Title(IntPtr h) {
        int n = GetWindowTextLength(h);
        if (n <= 0) return "";
        StringBuilder sb = new StringBuilder(n + 2);
        GetWindowText(h, sb, sb.Capacity);
        return sb.ToString();
    }

    public static string Rect(IntPtr h) {
        RECT r;
        if (!GetWindowRect(h, out r)) return "unreadable";
        return string.Format("({0},{1})-({2},{3}) {4}x{5}", r.Left, r.Top, r.Right, r.Bottom,
            r.Right - r.Left, r.Bottom - r.Top);
    }

    // Prefer a window owned by one of the tree PIDs. Only if none exists does it fall
    // back to a title match, so a second running instance cannot be picked by title.
    public static IntPtr FindWindow(uint[] pids, string needle) {
        IntPtr byPid = FindLargest(pids, null);
        if (byPid != IntPtr.Zero) return byPid;
        return FindLargest(null, needle);
    }

    private static IntPtr FindLargest(uint[] pids, string needle) {
        IntPtr best = IntPtr.Zero;
        int bestArea = 0;
        EnumWindows(delegate(IntPtr h, IntPtr l) {
            if (!IsWindowVisible(h)) return true;
            RECT r;
            if (!GetWindowRect(h, out r)) return true;
            int area = (r.Right - r.Left) * (r.Bottom - r.Top);
            if (area <= 0) return true;
            bool ok = false;
            if (pids != null && pids.Length > 0) {
                uint pid;
                GetWindowThreadProcessId(h, out pid);
                for (int i = 0; i < pids.Length; i++) { if (pids[i] == pid) { ok = true; break; } }
            } else if (!string.IsNullOrEmpty(needle)) {
                string t = Title(h);
                ok = t.IndexOf(needle, StringComparison.OrdinalIgnoreCase) >= 0;
            }
            if (!ok) return true;
            if (area > bestArea) { bestArea = area; best = h; }
            return true;
        }, IntPtr.Zero);
        return best;
    }

    // Gentle path first; the minimize/restore hammer is the w45-measured fallback that
    // actually activates a window when the plain call is refused by the foreground lock.
    public static bool Activate(IntPtr h) {
        if (h == IntPtr.Zero) return false;
        if (IsIconic(h)) ShowWindow(h, 9);
        SetForegroundWindow(h);
        Sleep(250);
        if (GetForegroundWindow() == h) return true;
        for (int i = 0; i < 3; i++) {
            ShowWindow(h, 6);
            Sleep(300);
            ShowWindow(h, 9);
            SetForegroundWindow(h);
            Sleep(250);
            if (GetForegroundWindow() == h) return true;
        }
        return false;
    }

    public static string ClickClient(IntPtr h, int x, int y) {
        if (h == IntPtr.Zero || !IsWindow(h)) return "SKIPPED: window handle is not a window";
        POINT p;
        p.X = x; p.Y = y;
        if (!ClientToScreen(h, ref p)) return "SKIPPED: ClientToScreen failed";
        SetCursorPos(p.X, p.Y);
        Sleep(120);
        mouse_event(0x0002, 0, 0, 0, UIntPtr.Zero); // LEFTDOWN
        Sleep(60);
        mouse_event(0x0004, 0, 0, 0, UIntPtr.Zero); // LEFTUP
        return string.Format("clicked client=({0},{1}) screen=({2},{3})", x, y, p.X, p.Y);
    }

    public static string ClientSize(IntPtr h) {
        RECT r;
        if (!GetClientRect(h, out r)) return "unreadable";
        return string.Format("{0}x{1}", r.Right - r.Left, r.Bottom - r.Top);
    }
}
"@
}

function Save-WindowShot {
    # Window capture, PowerShell side (w45's measured CopyFromScreen shape). CopyFromScreen
    # is used only when Activate() PROVED the game owns the foreground -- a region grab of a
    # background window photographs whatever is in front of it (w45 measured that capturing
    # the operator's browser and labelling it "gameplay"). The fallback is
    # PrintWindow(PW_RENDERFULLCONTENT), which asks the window to render itself; w73 proved
    # it on this game's menu. Returns a result string; never returns a bitmap.
    param([IntPtr]$Hwnd, [string]$Path)
    if ($Hwnd -eq [IntPtr]::Zero -or -not [PSmokeWin]::IsWindow($Hwnd)) {
        return 'SKIPPED: window handle is not a window'
    }
    $r = [PSmokeWin+RECT]::new()
    if (-not [PSmokeWin]::GetWindowRect($Hwnd, [ref]$r)) {
        return 'SKIPPED: GetWindowRect failed'
    }
    $w = $r.Right - $r.Left
    $hh = $r.Bottom - $r.Top
    if ($w -le 0 -or $hh -le 0) { return 'SKIPPED: empty window rect' }
    $fg = [PSmokeWin]::Activate($Hwnd)
    $bmp = $null
    $g = $null
    try {
        $bmp = New-Object System.Drawing.Bitmap($w, $hh, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        if ($fg) {
            $g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bmp.Size)
            $method = 'CopyFromScreen'
        } else {
            $hdc = $g.GetHdc()
            try { $ok = [PSmokeWin]::PrintWindow($Hwnd, $hdc, 2) }
            finally { $g.ReleaseHdc($hdc) }
            if (-not $ok) { return 'SKIPPED: not foreground and PrintWindow refused' }
            $method = 'PrintWindow'
        }
        $bmp.Save($Path, [System.Drawing.Imaging.ImageFormat]::Png)
        return ('method={0} foreground={1} rect=({2},{3})-({4},{5}) size={6}x{7}' -f
            $method, $(if ($fg) { 1 } else { 0 }), $r.Left, $r.Top, $r.Right, $r.Bottom, $w, $hh)
    } catch {
        return ('SKIPPED: {0}: {1}' -f $_.Exception.GetType().Name, $_.Exception.Message)
    } finally {
        if ($g) { $g.Dispose() }
        if ($bmp) { $bmp.Dispose() }
    }
}

# ---------------------------------------------------------------------------------------
# Parameter resolution and preflight (both modes)
# ---------------------------------------------------------------------------------------

if ($TimeoutSeconds -lt 15) { $TimeoutSeconds = 15 }
if ($LogGraceSeconds -lt 5) { $LogGraceSeconds = 5 }
if ([string]::IsNullOrWhiteSpace($Tag)) { $Tag = 'run' }
$Tag = $Tag -replace '[^A-Za-z0-9_.-]', '-'

try { $exePath = Resolve-AbsPath $Exe } catch { $exePath = $Exe }
if (-not (Test-Path -LiteralPath $exePath -PathType Leaf)) {
    Write-Output "USAGE: exe not found: $exePath"
    exit 3
}
$logPath = Resolve-AbsPath $Log

if (-not (Test-Path -LiteralPath $ShotsDir -PathType Container)) {
    $null = New-Item -ItemType Directory -Force -Path $ShotsDir
}
if (-not (Test-Path -LiteralPath (Split-Path $logPath -Parent) -PathType Container)) {
    $null = New-Item -ItemType Directory -Force -Path (Split-Path $logPath -Parent)
}

# Work dir and project root. Two archive shapes are supported:
#   real binary:  <archive>\Windows\NightWithGrandpa\Binaries\Win64\<exe>
#                 -> project root is two levels above the exe dir
#   root stub:    <archive>\Windows\<exe>
#                 -> project root is <exeDir>\NightWithGrandpa
$exeDir = Split-Path -Parent $exePath
$projCandidates = @(
    (Split-Path -Parent (Split-Path -Parent $exeDir)),
    (Join-Path $exeDir 'NightWithGrandpa')
)
$projRoot = $null
foreach ($cand in $projCandidates) {
    if ($cand -and (Test-Path -LiteralPath (Join-Path $cand 'Content') -PathType Container)) {
        $projRoot = $cand
        break
    }
}
$workDir = if ($projRoot) { $projRoot } else { $exeDir }
$defaultLog = if ($projRoot) { Join-Path $projRoot 'Saved\Logs\NightWithGrandpa.log' } else { $null }

$exeItem = Get-Item -LiteralPath $exePath
Probe 'mode' $(if ($DryRun) { 'DRYRUN' } else { 'RUN' })
Probe 'exe' $exePath
Probe 'exe_size_bytes' $exeItem.Length
try { Probe 'exe_sha256' (Get-FileHash -LiteralPath $exePath -Algorithm SHA256).Hash }
catch { Probe 'exe_sha256' 'UNREADABLE' }
Probe 'work_dir' $workDir
Probe 'project_root' $(if ($projRoot) { $projRoot } else { '(not detected)' })
Probe 'log_path' $logPath
Probe 'log_preexisting' ([bool](Test-Path -LiteralPath $logPath))
Probe 'default_log' $(if ($defaultLog) { $defaultLog } else { '(none)' })
$defaultPreLen = 0
if ($defaultLog -and (Test-Path -LiteralPath $defaultLog -PathType Leaf)) {
    $defaultPreLen = (Get-Item -LiteralPath $defaultLog).Length
}
Probe 'default_log_prelen' $defaultPreLen
Probe 'timeout_s' $TimeoutSeconds
Probe 'log_grace_s' $LogGraceSeconds
Probe 'menu_settle_s' $MenuSettleSeconds
Probe 'exec_cmds' $(if ($NoExecCmds) { '(omitted)' } else { $ExecCmds })
Probe 'click_play' ([bool]$ClickPlay)
if ($ClickPlay) {
    Probe 'click_client' ("{0},{1}" -f $PlayClientX, $PlayClientY)
}
Probe 'shots_dir' $ShotsDir

# The capture stack must load in both modes: a screenshot harness whose capture path
# cannot even instantiate is a harness that fails at minute 14, not at minute 0.
try {
    $screen = [System.Windows.Forms.Screen]::PrimaryScreen
    Probe 'screen_primary' $screen.Bounds.ToString()
    Probe 'screen_count' ([System.Windows.Forms.Screen]::AllScreens.Count)
} catch {
    Write-Output "USAGE: capture stack failed to load: $($_.Exception.Message)"
    exit 3
}

if ($DryRun) {
    Write-Output 'CHECK launch_argv=(not launched: -DryRun)'
    Write-Output 'OUTCOME=DRYRUN exe_ok=1 log_found=0 menu=0 outcome=0 shot=(none) elapsed_s=0 window=0'
    exit 0
}

# ---------------------------------------------------------------------------------------
# Launch
# ---------------------------------------------------------------------------------------

if (Test-Path -LiteralPath $logPath) {
    # Freshness: a stale abslog from a previous run would let yesterday's menu line pass
    # today's smoke. Delete it before launch and record that we did.
    Remove-Item -LiteralPath $logPath -Force
    Probe 'log_removed_stale' 1
} else {
    Probe 'log_removed_stale' 0
}

$exeArgs = @(
    "-abslog=$logPath"
    '-windowed'
    '-ResX=1280'
    '-ResY=720'
    '-nosplash'
)
if (-not $NoExecCmds -and -not [string]::IsNullOrWhiteSpace($ExecCmds)) {
    $exeArgs += "-ExecCmds=$ExecCmds"
}
# Start-Process joins the array with spaces; quote any element that contains one.
$exeArgs = @($exeArgs | ForEach-Object { if ($_ -match '\s') { '"' + $_ + '"' } else { $_ } })
Probe 'launch_argv' ($exeArgs -join ' ')

# Record other game processes BEFORE launch, read-only. Never kill them: this harness
# kills only its own tree, by exact PID.
$preexisting = @(Get-Process -ErrorAction SilentlyContinue |
    Where-Object { $_.ProcessName -like 'GrandpaNight*' })
Probe 'preexisting_game_processes' $preexisting.Count
if ($preexisting.Count -gt 0) {
    Probe 'preexisting_game_pids' (($preexisting | ForEach-Object { $_.Id }) -join ',')
    Write-Output 'WARNING: other GrandpaNight processes are running; window discovery could be confused.'
}

$startedAt = Get-Date
$p = Start-Process -FilePath $exePath -ArgumentList $exeArgs -WorkingDirectory $workDir -PassThru
$gamePid = $p.Id
Probe 'pid' $gamePid
Probe 'launched_at' $startedAt.ToString('o')

# ---------------------------------------------------------------------------------------
# Poll with a deadline. No unbounded wait exists in this script.
# ---------------------------------------------------------------------------------------

$deadline = $startedAt.AddSeconds($TimeoutSeconds)
$windowSeen = $false
$hwnd = [IntPtr]::Zero
$windowAt = $null
$windowTitle = ''
$rootExited = $false
$earlyExit = $false
$earlyExitCode = $null
$lastHeartbeat = $startedAt

$logFound = $false
$activeLog = $null
$logSkipBytes = 0
$logProbeDone = $false
$logAdoptedDefault = $false

$menuCount = 0
$surviveCount = 0
$failCount = 0
$playCount = 0
$menuFirstAt = $null
$outcomeFirstAt = $null
$playFirstAt = $null

$menuShot = $null
$menuShotDone = $false
$finalShot = $null
$clickAttempts = 0
$nextClickAt = $startedAt
$clickConfirmed = $false
$clickLines = @()

$treePids = @($gamePid)
$lastText = ''

while ($true) {
    $now = Get-Date
    if ($now -ge $deadline) {
        Probe 'deadline_reached_s' $TimeoutSeconds
        break
    }
    Start-Sleep -Seconds 2

    # MainWindowHandle is CACHED on the Process object; without Refresh() it stays zero
    # forever and a healthy window reads as "never started". w45_beta_smoke.ps1 does the
    # same Refresh() in its wait loop for this reason.
    try { $p.Refresh() } catch { }

    # --- liveness across the whole tree (the root stub may exit before the game does) ---
    $treePids = @(Get-TreePids $gamePid)
    $alivePids = @($treePids | Where-Object { Get-Process -Id $_ -ErrorAction SilentlyContinue })
    if ($p.HasExited -and -not $rootExited) {
        $rootExited = $true
        Probe 'root_exited_at_s' ([int]((Get-Date) - $startedAt).TotalSeconds)
        try { Probe 'root_exit_code' $p.ExitCode } catch { }
    }
    if ($alivePids.Count -eq 0) {
        $earlyExit = $true
        $earlyExitCode = $null
        if ($p.HasExited) { try { $earlyExitCode = $p.ExitCode } catch { } }
        Probe 'all_processes_dead_at_s' ([int]((Get-Date) - $startedAt).TotalSeconds)
        break
    }

    # --- window discovery ---
    if (-not $windowSeen) {
        $cand = [IntPtr]::Zero
        if ($p.HasExited -eq $false -and $p.MainWindowHandle -ne [IntPtr]::Zero) {
            $cand = $p.MainWindowHandle
        } else {
            $cand = [PSmokeWin]::FindWindow([uint32[]]$treePids, 'NightWithGrandpa')
        }
        if ($cand -ne [IntPtr]::Zero) {
            $windowSeen = $true
            $hwnd = $cand
            $windowAt = Get-Date
            $windowTitle = [PSmokeWin]::Title($hwnd)
            Probe 'window_at_s' ([int]($windowAt - $startedAt).TotalSeconds)
            Probe 'window_hwnd' ('0x{0:X}' -f $hwnd.ToInt64())
            Probe 'window_title' $windowTitle
            Probe 'window_rect' ([PSmokeWin]::Rect($hwnd))
            Probe 'window_client' ([PSmokeWin]::ClientSize($hwnd))
        }
    }

    # --- log discovery: -abslog first, then the packaged default at the grace deadline ---
    if (-not $logFound) {
        if (Test-Path -LiteralPath $logPath -PathType Leaf) {
            $logFound = $true
            $activeLog = $logPath
            $logSkipBytes = 0
            Probe 'log_found' $activeLog
            Probe 'log_found_at_s' ([int]((Get-Date) - $startedAt).TotalSeconds)
        } elseif (-not $logProbeDone -and ((Get-Date) - $startedAt).TotalSeconds -ge $LogGraceSeconds) {
            $logProbeDone = $true
            Probe 'abslog_absent_after_s' $LogGraceSeconds
            if ($defaultLog -and (Test-Path -LiteralPath $defaultLog -PathType Leaf)) {
                $logFound = $true
                $activeLog = $defaultLog
                $logSkipBytes = $defaultPreLen
                $logAdoptedDefault = $true
                Probe 'default_log_adopted' $activeLog
                Probe 'default_log_skip_bytes' $defaultPreLen
            } else {
                Probe 'log_absent' 1
                Write-Output 'NOTE: no log appeared and no packaged default log exists. A Shipping build compiles logging out; this run is window-and-screenshot only.'
            }
        }
    }

    # --- scan whatever log is active ---
    if ($logFound) {
        $txt = Read-LogText -Path $activeLog -SkipBytes $logSkipBytes
        if ($null -ne $txt) {
            $lastText = $txt
            $menuCount = Count-Marker $txt 'menu page=EGNMenuPage::MainMenu'
            $surviveCount = Count-Marker $txt 'night survived|event=OnNightSurvived'
            $failCount = Count-Marker $txt 'night failed|event=OnNightFailed'
            $playCount = Count-Marker $txt 'menu play RESUMED|menu play level='
            if ($menuCount -gt 0 -and $null -eq $menuFirstAt) {
                $menuFirstAt = Get-Date
                Probe 'menu_line_first_at_s' ([int]($menuFirstAt - $startedAt).TotalSeconds)
            }
            if (($surviveCount + $failCount) -gt 0 -and $null -eq $outcomeFirstAt) {
                $outcomeFirstAt = Get-Date
                Probe 'outcome_line_first_at_s' ([int]($outcomeFirstAt - $startedAt).TotalSeconds)
                Probe 'outcome_line_sample' (($txt -split "`r?`n" | Where-Object {
                            $_ -match 'night survived|night failed|event=OnNight' } | Select-Object -First 1))
            }
            if ($playCount -gt 0 -and $null -eq $playFirstAt) {
                $playFirstAt = Get-Date
                Probe 'play_line_first_at_s' ([int]($playFirstAt - $startedAt).TotalSeconds)
                $clickConfirmed = $true
            }
        }
    }

    # --- menu screenshot once the window has settled ---
    if ($windowSeen -and -not $menuShotDone -and
        ((Get-Date) - $windowAt).TotalSeconds -ge $MenuSettleSeconds) {
        $menuShotDone = $true
        $shotFile = Join-Path $ShotsDir ("packaged_smoke_{0}_menu_{1}.png" -f $Tag, (Get-Date -Format 'yyyyMMdd_HHmmss'))
        $shotResult = Save-WindowShot -Hwnd $hwnd -Path $shotFile
        Probe 'shot_menu' $shotResult
        Probe 'shot_menu_at' ((Get-Date).ToString('o'))
        if ($shotResult -like 'method=*') {
            Probe 'shot_menu_path' $shotFile
            $menuShot = $shotFile
        }
    }

    # --- optional Play click (Shipping has no -ExecCmds and no log; this is its only path) ---
    if ($ClickPlay -and $windowSeen -and -not $clickConfirmed -and $clickAttempts -lt 3 -and
        $menuShotDone -and (Get-Date) -ge $nextClickAt) {
        if ($lastText -match 'autoplay OK') {
            # Burn the attempt budget so this reports once, not every poll for 15 minutes.
            $clickAttempts = 3
            Probe 'click_skipped' 'autoplay already dismissed the front end'
        } else {
            $clickAttempts++
            $nextClickAt = (Get-Date).AddSeconds(25)
            if ([PSmokeWin]::GetForegroundWindow() -eq $hwnd -or [PSmokeWin]::Activate($hwnd)) {
                $clickLines += [PSmokeWin]::ClickClient($hwnd, $PlayClientX, $PlayClientY)
                Probe ("click_play_attempt_{0}" -f $clickAttempts) $clickLines[-1]
            } else {
                $clickLines += 'SKIPPED: could not foreground the game window'
                Probe ("click_play_attempt_{0}" -f $clickAttempts) $clickLines[-1]
            }
        }
    }

    # --- heartbeat, so a long run is visibly alive ---
    if (((Get-Date) - $lastHeartbeat).TotalSeconds -ge 30) {
        $lastHeartbeat = Get-Date
        $logSize = if ($activeLog -and (Test-Path -LiteralPath $activeLog)) { (Get-Item -LiteralPath $activeLog).Length } else { 0 }
        Write-Output ("t={0}s alive={1} window={2} log_bytes={3} menu={4} outcome={5} play={6} shot={7}" -f
            [int]((Get-Date) - $startedAt).TotalSeconds,
            $alivePids.Count, $(if ($windowSeen) { 1 } else { 0 }),
            $logSize, $menuCount, ($surviveCount + $failCount), $playCount,
            $(if ($menuShot) { 1 } else { 0 }))
    }

    # --- terminal outcome: stop polling, keep the receipt ---
    if (($surviveCount + $failCount) -gt 0) {
        Probe 'outcome_reached_at_s' ([int]((Get-Date) - $startedAt).TotalSeconds)
        break
    }
}

# ---------------------------------------------------------------------------------------
# Final screenshot (process still alive), then kill the exact tree
# ---------------------------------------------------------------------------------------

if ($windowSeen -and -not $earlyExit) {
    $finalFile = Join-Path $ShotsDir ("packaged_smoke_{0}_final_{1}.png" -f $Tag, (Get-Date -Format 'yyyyMMdd_HHmmss'))
    $finalResult = Save-WindowShot -Hwnd $hwnd -Path $finalFile
    Probe 'shot_final' $finalResult
    Probe 'shot_final_at' ((Get-Date).ToString('o'))
    if ($finalResult -like 'method=*') {
        Probe 'shot_final_path' $finalFile
        $finalShot = $finalFile
    }
} elseif (-not $windowSeen) {
    Probe 'shot_final' 'SKIPPED: no window was ever found'
}

$treeAtKill = @(Get-TreePids $gamePid)
Probe 'kill_tree_pids' ($treeAtKill -join ',')
if (-not $earlyExit) {
    $null = & "$env:SystemRoot\System32\taskkill.exe" /PID $gamePid /T /F 2>$null
    Probe 'taskkill_exit' $LASTEXITCODE
}
$killDeadline = (Get-Date).AddSeconds(10)
while ((Get-Date) -lt $killDeadline) {
    $still = @($treeAtKill | Where-Object { Get-Process -Id $_ -ErrorAction SilentlyContinue })
    if ($still.Count -eq 0) { break }
    Start-Sleep -Milliseconds 500
}
$still = @($treeAtKill | Where-Object { Get-Process -Id $_ -ErrorAction SilentlyContinue })
if ($still.Count -gt 0) {
    # The tree walk can miss a grandchild reparented after the root died. The exact-PID
    # fallback covers the recorded tree only; it never falls back to a name wildcard.
    Probe 'kill_fallback_pids' (($still | ForEach-Object { $_.Id }) -join ',')
    foreach ($procId in @($still | ForEach-Object { $_.Id })) {
        Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 1
    $still = @($treeAtKill | Where-Object { Get-Process -Id $_ -ErrorAction SilentlyContinue })
}
Probe 'processes_remaining' $still.Count

# ---------------------------------------------------------------------------------------
# Post-mortem: final counts from the log, with a bounded retry (the engine holds the
# -abslog handle open until the process is fully dead; a read that throws must not
# become a zero that reads like a clean run).
# ---------------------------------------------------------------------------------------

if ($logFound) {
    $finalText = $null
    for ($i = 0; $i -lt 20; $i++) {
        $finalText = Read-LogText -Path $activeLog -SkipBytes $logSkipBytes
        if ($null -ne $finalText) { break }
        Start-Sleep -Milliseconds 250
    }
    if ($null -ne $finalText) {
        $menuCount = Count-Marker $finalText 'menu page=EGNMenuPage::MainMenu'
        $surviveCount = Count-Marker $finalText 'night survived|event=OnNightSurvived'
        $failCount = Count-Marker $finalText 'night failed|event=OnNightFailed'
        $playCount = Count-Marker $finalText 'menu play RESUMED|menu play level='
        $logSizeFinal = if (Test-Path -LiteralPath $activeLog) { (Get-Item -LiteralPath $activeLog).Length } else { 0 }
        Probe 'final_log' $activeLog
        Probe 'final_log_bytes' $logSizeFinal
    } else {
        Probe 'final_log' 'UNREADABLE after 20 bounded retries - counts below are from the last in-run scan'
    }
} else {
    Probe 'final_log' '(no log existed for this run)'
}

Probe 'log_default_adopted' $(if ($logAdoptedDefault) { 1 } else { 0 })
Probe 'menu_lines' $menuCount
Probe 'outcome_lines' ($surviveCount + $failCount)
Probe 'outcome_survive_lines' $surviveCount
Probe 'outcome_fail_lines' $failCount
Probe 'play_lines' $playCount
Probe 'window_seen' $(if ($windowSeen) { 1 } else { 0 })
Probe 'early_exit' $(if ($earlyExit) { 1 } else { 0 })
if ($earlyExit) { Probe 'early_exit_code' $earlyExitCode }

$elapsed = [int]((Get-Date) - $startedAt).TotalSeconds
$menuObserved = $menuCount -gt 0
$outcomeObserved = ($surviveCount + $failCount) -gt 0

if (-not $windowSeen) {
    $code = 2
    $outcomeName = 'NO_WINDOW'
} elseif ($menuObserved -or $outcomeObserved) {
    $code = 0
    $outcomeName = 'PASS'
} else {
    $code = 1
    $outcomeName = 'NO_EVIDENCE'
}

$shotForReceipt = if ($menuShot) { $menuShot } elseif ($finalShot) { $finalShot } else { '(none)' }
Write-Output ("OUTCOME={0} log_found={1} menu={2} outcome={3} shot={4} elapsed_s={5} window={6} early_exit={7} code={8}" -f
    $outcomeName,
    $(if ($logFound) { 1 } else { 0 }),
    [int]$menuObserved,
    [int]$outcomeObserved,
    $shotForReceipt,
    $elapsed,
    $(if ($windowSeen) { 1 } else { 0 }),
    $(if ($earlyExit) { 1 } else { 0 }),
    $code)
exit $code
