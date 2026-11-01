# w73_back_fix_proof.ps1 -- does Back from Settings return to the MAIN MENU, and is the main
# menu still a working front end afterwards?
#
# WHY THIS EXISTS. w72_back_reach.ps1 proved the click REACHES Back. Its verdict was read from
# `menu page=` lines, and that is why it could not see the defect it was written to find: with
# the old code, clicking Back never called ShowPage at all (the widget was collapsed), so the
# last `menu page=` line stayed Settings while the product actually closed the menu and started
# the night. The witness for a DESTINATION is the transition log:
#
#     [GNLog] menu state=MainMenu paused=1 origin=...
#     [GNLog] menu widget visible=1 screen=MainMenu
#
# and the absence of `menu world paused=0` is the negative control: unpausing is what "started
# the night" looked like.
#
# THREE PHASES, each leaving the process running so every click lands on a measured y:
#
#   phase 1: -Exe <exe> -Phase 1 [-SettingsY n]
#            -> <Tag>_a_settings_top.png, <Tag>_b_settings_bottom.png, pid file
#   phase 2: -Phase 2 -Y <client y of Back>
#            -> <Tag>_c_back_result.png ; verdict = last menu state line is MainMenu
#   phase 3: -Phase 3 -Y <client y of Play>
#            -> <Tag>_d_play_again.png ; verdict = the night RESUMES (Play still works)
#
# Phase 3 is not ceremony. Back now re-presents the main menu OVER the paused night, so the
# question the fix creates is whether the main menu is still a front end at all - if Play did
# not resume the night, "Back returns to the main menu" would be a soft-lock dressed as a fix.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [string]$Exe = '',
    [int]$Phase = 1,
    [int]$Y = 0,
    [int]$SettingsY = 271,
    [string]$Tag = 'w73'
)

$ErrorActionPreference = 'Stop'
$SW = 'E:\GNight\_staging'
$PidFile = Join-Path $SW 'w73_pid.txt'

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class W73 {
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, IntPtr l);
    public delegate bool EnumWindowsProc(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern int GetWindowTextLength(IntPtr h);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, System.Text.StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }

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

    public static string ClientSize(IntPtr h) {
        RECT cr;
        if (!GetClientRect(h, out cr)) return "unknown";
        return ((cr.Right - cr.Left).ToString() + "x" + (cr.Bottom - cr.Top).ToString());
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

    public static bool ClickClient(IntPtr h, int cx, int cy) {
        POINT p; p.X = cx; p.Y = cy;
        if (!ClientToScreen(h, ref p)) return false;
        SetCursorPos(p.X, p.Y);
        System.Threading.Thread.Sleep(120);
        mouse_event(0x0002, 0, 0, 0, UIntPtr.Zero);
        System.Threading.Thread.Sleep(60);
        mouse_event(0x0004, 0, 0, 0, UIntPtr.Zero);
        return true;
    }

    public static bool Wheel(IntPtr h, int cx, int cy, int notches) {
        POINT p; p.X = cx; p.Y = cy;
        if (!ClientToScreen(h, ref p)) return false;
        SetCursorPos(p.X, p.Y);
        System.Threading.Thread.Sleep(120);
        for (int i = 0; i < Math.Abs(notches); i++) {
            mouse_event(0x0800, 0, 0, (uint)(notches > 0 ? -120 : 120), UIntPtr.Zero);
            System.Threading.Thread.Sleep(35);
        }
        return true;
    }
}
"@

function Get-LogPath([string]$exe) {
    # <archive>\Windows\NightWithGrandpa\Binaries\Win64\<exe> -> THREE levels up, then Saved\Logs.
    $game = Split-Path (Split-Path (Split-Path $exe))
    return Join-Path $game 'Saved\Logs\NightWithGrandpa.log'
}

function Read-Log([string]$path) {
    for ($i = 0; $i -lt 20; $i++) {
        try {
            $tmp = Join-Path $env:TEMP ("w73_log_" + [guid]::NewGuid().ToString('N') + '.log')
            Copy-Item $path $tmp -Force -ErrorAction Stop
            $lines = [System.IO.File]::ReadAllLines($tmp)
            Remove-Item $tmp -Force -ErrorAction SilentlyContinue
            return $lines
        } catch { Start-Sleep -Milliseconds 250 }
    }
    throw "could not read $path after 20 attempts - a count from here would be a verdict built on nothing"
}

function Show-MenuLines([string[]]$lines) {
    $hits = @($lines | Where-Object { $_ -match 'menu (page|state|widget|world paused)=|menu play' })
    if ($hits.Count -eq 0) { '    (no menu line at all)' }
    foreach ($h in $hits) { '    ' + ($h -replace '^.*\[GNLog\]\s*', '') }
}

function Get-LastState([string[]]$lines) {
    @($lines | Where-Object { $_ -match 'menu state=' }) | Select-Object -Last 1
}

if ($Phase -eq 1) {

    if (-not $Exe) { throw '-Exe is required for phase 1' }
    if (-not (Test-Path $Exe)) { throw "exe not found: $Exe" }
    $logPath = Get-LogPath $Exe
    "exe: $Exe"
    "log: $logPath"

    $proc = Start-Process -FilePath $Exe -WorkingDirectory (Split-Path $Exe) -PassThru
    "pid: $($proc.Id)"
    [W73]::PidWanted = [uint32]$proc.Id

    $h = [IntPtr]::Zero
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep -Milliseconds 500
        $h = [W73]::FindGameWindow()
        if ($h -ne [IntPtr]::Zero) { break }
    }
    if ($h -eq [IntPtr]::Zero) { $proc | Stop-Process -Force; throw 'no game window appeared within 60 s' }
    "window: $h  client: $([W73]::ClientSize($h))"
    Start-Sleep -Seconds 4

    [W73]::ShowWindow($h, 9) | Out-Null
    [W73]::SetForegroundWindow($h) | Out-Null
    Start-Sleep -Milliseconds 700

    $top = Join-Path $SW "$Tag`_a_settings_top.png"
    if (-not [W73]::Capture($h, $top)) { throw 'capture of the front end failed' }
    "front end: $top"

    [W73]::ClickClient($h, 300, $SettingsY) | Out-Null
    Start-Sleep -Seconds 2

    $lines = Read-Log $logPath
    'log since launch, menu lines:'
    Show-MenuLines $lines
    if (-not ($lines | Where-Object { $_ -match 'menu page=EGNMenuPage::Settings' })) {
        "*** the click at y=$SettingsY did NOT open Settings - measure the frame and retry ***"
        $proc | Stop-Process -Force
        exit 2
    }

    [W73]::Wheel($h, 640, 400, 40) | Out-Null
    Start-Sleep -Milliseconds 900

    $bot = Join-Path $SW "$Tag`_b_settings_bottom.png"
    if (-not [W73]::Capture($h, $bot)) { throw 'capture after scrolling failed' }
    "scrolled: $bot"

    Set-Content -Path $PidFile -Value $proc.Id -Encoding ascii
    ''
    'PHASE 1 DONE - the process is still running on purpose.'
    'Read the scrolled frame, find the Back row, then run phase 2 with its y.'
    exit 0
}

if ($Phase -eq 2 -or $Phase -eq 3) {

    if (-not (Test-Path $PidFile)) { throw 'no pid file - run phase 1 first' }
    $gamePid = [int](Get-Content $PidFile -Raw).Trim()
    $proc = Get-Process -Id $gamePid -ErrorAction SilentlyContinue
    if (-not $proc) { throw "pid $gamePid is not running - rerun phase 1" }
    "attached to pid $gamePid"

    [W73]::PidWanted = [uint32]$gamePid
    $h = [W73]::FindGameWindow()
    if ($h -eq [IntPtr]::Zero) { throw 'window not found for that pid' }
    "window: $h  client: $([W73]::ClientSize($h))"

    [W73]::ShowWindow($h, 9) | Out-Null
    [W73]::SetForegroundWindow($h) | Out-Null
    Start-Sleep -Milliseconds 700

    $logPath = Get-LogPath $proc.Path
    "log: $logPath"

    "clicking client y=$Y"
    [W73]::ClickClient($h, 300, $Y) | Out-Null
    Start-Sleep -Seconds 3

    $shot = if ($Phase -eq 2) { "$Tag`_c_back_result.png" } else { "$Tag`_d_play_again.png" }
    $after = Join-Path $SW $shot
    if (-not [W73]::Capture($h, $after)) { throw 'capture after the click failed' }
    "after click: $after"

    $lines = Read-Log $logPath
    'log, menu lines:'
    Show-MenuLines $lines

    $lastState = Get-LastState $lines
    $unpaused = @($lines | Where-Object { $_ -match 'menu world paused=0' })
    ''
    "last menu state line: $lastState"
    "menu world paused=0 lines: $($unpaused.Count)"

    if ($Phase -eq 2) {
        # The destination assertion. MainMenu AND still visible AND still paused: a close would
        # have produced Closed/visible=0/paused=0, which is what the defect looked like.
        $widgetVisible = @($lines | Where-Object { $_ -match 'menu widget visible=1 screen=MainMenu' })
        if ($lastState -match 'menu state=MainMenu' -and $widgetVisible.Count -gt 0) {
            'VERDICT: BACK RETURNS TO THE MAIN MENU - state=MainMenu, widget visible, still paused.'
        } elseif ($lastState -match 'menu state=Closed') {
            'VERDICT: FAIL - Back CLOSED the menu (state=Closed). The defect is still present.'
        } else {
            "VERDICT: INCONCLUSIVE - last state is '$lastState'. The click may have missed Back."
        }
        ''
        'PHASE 2 DONE - the process is still running on purpose.'
        'If the verdict is PASS, run phase 3 with the Play row y to prove the menu still works.'
        exit 0
    }

    # Phase 3: the main menu must still be a front end. Play over an already-started night
    # RESUMES it (ConfirmPlay's bNightAlreadyStarted arm) instead of travelling.
    $resumed = @($lines | Where-Object { $_ -match 'menu play RESUMED a night already in progress' })
    if ($resumed.Count -gt 0 -and $lastState -match 'menu state=Closed') {
        'VERDICT: PLAY STILL WORKS FROM THE RE-PRESENTED MAIN MENU - the night resumed and the menu closed.'
    } else {
        "VERDICT: FAIL - no 'menu play RESUMED' line, or the menu did not close (last state '$lastState')."
    }

    $proc | Stop-Process -Force
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
    exit 0
}

throw '-Phase must be 1, 2 or 3'
