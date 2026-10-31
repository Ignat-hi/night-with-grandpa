# DOES A PLAYER ACTUALLY LEAVE THE SETTINGS PAGE?
# ------------------------------------------------
# The render gate (AGENTS.md section 4.1) asks three questions, and the second one is the one
# this project has already failed once: "can the player leave it?" The settings page shipped as a
# single row with no Back button, and every assertion was green while that was true, because an
# assertion is a claim about a field and leaving is a claim about an input path.
#
# What is already proven (2026-11-01, Research\w68_english_menu_receipt_2026-11-01.md section 9.5):
#   - the page is a UScrollBox with SetScrollBarVisibility(Visible)
#   - the scrollbar RENDERS in a packaged window: 440 of 440 px above L>55 at x=1233, thumb
#     R120 G120 B124 against track R62 G64 B70 (~4.9:1), correctly proportioned for ~18 of 24 rows
#   - the Back row EXISTS in the tree (GNMenuWidget.cpp:2641) and the suite pins its count
#
# What is NOT proven: that a real mouse wheel scrolls the list to the bottom and a real click on
# Back returns to the main menu. That is this script. It is deliberately NOT an assertion over the
# widget tree - the tree was never in doubt.
#
# WHY TWO PHASES. Back's y after scrolling is not known a priori, and guessing it would be the
# same mistake as pinning a layout constant (which is how the accent-bar test came to probe a
# hardcoded column and report a defect that was not there). So phase 1 scrolls and LEAVES THE
# PROCESS RUNNING, the operator or the model reads the frame to find where Back actually is, and
# phase 2 clicks that y. The y is then a measurement, not an assumption.
#
#   phase 1:  w72_back_reach.ps1 -Exe <game exe> -Phase 1
#             -> w72_a_settings_top.png, w72_b_settings_bottom.png, PID written to w72_pid.txt
#   phase 2:  w72_back_reach.ps1 -Phase 2 -Y <client y of the Back row>
#             -> w72_c_after_click.png, and the log's menu page= lines decide the verdict
#
# The verdict is read from the PRODUCT's own log line (menu page=EGNMenuPage::MainMenu), not from
# the pixels, because "the page changed" is what leaving means and nothing else can show it.

param(
    [string]$Exe = '',
    [int]$Phase = 1,
    [int]$Y = 0,
    [int]$SettingsY = 176,
    [string]$Tag = 'w72'
)

$ErrorActionPreference = 'Stop'
$SW = 'E:\GNight\_staging'
$PidFile = Join-Path $SW 'w72_pid.txt'

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class W72 {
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

    // client (x,y) -> screen, then a real click
    public static bool ClickClient(IntPtr h, int cx, int cy) {
        POINT p; p.X = cx; p.Y = cy;
        if (!ClientToScreen(h, ref p)) return false;
        SetCursorPos(p.X, p.Y);
        System.Threading.Thread.Sleep(120);
        mouse_event(0x0002, 0, 0, 0, UIntPtr.Zero);   // left down
        System.Threading.Thread.Sleep(60);
        mouse_event(0x0004, 0, 0, 0, UIntPtr.Zero);   // left up
        return true;
    }

    // negative delta = scroll down; 120 per notch is the Windows default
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
    # <archive>\Windows\NightWithGrandpa\Binaries\Win64\<exe>  ->  walk up THREE levels to the game
    # root, then into Saved\Logs. Two levels lands on ...\Binaries\Saved\Logs, which does not exist
    # and which would have made every Read-Log call throw into the retry loop and then into the
    # "could not read" guard - i.e. a loud failure, but a confusing one.
    $game = Split-Path (Split-Path (Split-Path $exe))
    return Join-Path $game 'Saved\Logs\NightWithGrandpa.log'
}

function Read-Log([string]$path) {
    # the engine holds the file open; copy with a bounded retry, then read the copy.
    # A throw swallowed here would turn every count into 0-from-a-null-array, which looks
    # exactly like a clean run built on no data (AGENTS.md section 3, trap 5b).
    for ($i = 0; $i -lt 20; $i++) {
        try {
            $tmp = Join-Path $env:TEMP ("w72_log_" + [guid]::NewGuid().ToString('N') + '.log')
            Copy-Item $path $tmp -Force -ErrorAction Stop
            $lines = [System.IO.File]::ReadAllLines($tmp)
            Remove-Item $tmp -Force -ErrorAction SilentlyContinue
            return $lines
        } catch { Start-Sleep -Milliseconds 250 }
    }
    throw "could not read $path after 20 attempts - a count from here would be a verdict built on nothing"
}

function Show-MenuPages([string[]]$lines) {
    $hits = @($lines | Where-Object { $_ -match 'menu page=' })
    if ($hits.Count -eq 0) { '    (no menu page= line at all)' }
    foreach ($h in $hits) { '    ' + ($h -replace '^.*\[GNLog\]\s*', '') }
}

if ($Phase -eq 1) {

    if (-not $Exe) { throw '-Exe is required for phase 1' }
    if (-not (Test-Path $Exe)) { throw "exe not found: $Exe" }
    $logPath = Get-LogPath $Exe
    "exe: $Exe"
    "log: $logPath"

    $logBefore = if (Test-Path $logPath) { (Get-Item $logPath).Length } else { 0 }

    $proc = Start-Process -FilePath $Exe -WorkingDirectory (Split-Path $Exe) -PassThru
    "pid: $($proc.Id)"
    [W72]::PidWanted = [uint32]$proc.Id

    $h = [IntPtr]::Zero
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep -Milliseconds 500
        $h = [W72]::FindGameWindow()
        if ($h -ne [IntPtr]::Zero) { break }
    }
    if ($h -eq [IntPtr]::Zero) { $proc | Stop-Process -Force; throw 'no game window appeared within 60 s' }
    "window: $h"
    Start-Sleep -Seconds 4    # let the front end finish drawing

    [W72]::ShowWindow($h, 9) | Out-Null
    [W72]::SetForegroundWindow($h) | Out-Null
    Start-Sleep -Milliseconds 700

    $top = Join-Path $SW "$Tag`_a_settings_top.png"
    if (-not [W72]::Capture($h, $top)) { throw 'capture of the front end failed' }
    "front end: $top"

    # The Settings row's y is a PARAMETER, not a constant, because it is a property of the client
    # size and the client size is not fixed: the w67 probe drove a 1280x720 client where the bands
    # sit at 136/172/208, and this run got a 1920x1080 client where the same three rows sit at
    # ~226/~271/~333 (45 px pitch). Clicking 176 on the larger client lands above the first row,
    # changes nothing, and looks exactly like "the menu ignored the click" - which is what the
    # first attempt at this test produced. Measure the frame, pass the number.
    [W72]::ClickClient($h, 300, $SettingsY) | Out-Null
    Start-Sleep -Seconds 2

    $lines = Read-Log $logPath
    "log since launch, menu pages:"
    Show-MenuPages $lines
    if (-not ($lines | Where-Object { $_ -match 'menu page=EGNMenuPage::Settings' })) {
        "*** the click at y=$SettingsY did NOT open Settings - the frame must be measured again ***"
    }

    # scroll the list to the bottom: cursor over the row area, 40 notches down
    [W72]::Wheel($h, 640, 400, 40) | Out-Null
    Start-Sleep -Milliseconds 900

    $bot = Join-Path $SW "$Tag`_b_settings_bottom.png"
    if (-not [W72]::Capture($h, $bot)) { throw 'capture after scrolling failed' }
    "scrolled: $bot"

    Set-Content -Path $PidFile -Value $proc.Id -Encoding ascii
    "pid written to $PidFile"
    ''
    'PHASE 1 DONE - the process is still running on purpose.'
    'Read the two frames, find the Back row in the scrolled one, then run phase 2 with its y.'
    exit 0
}

if ($Phase -eq 2) {

    if (-not (Test-Path $PidFile)) { throw "no pid file - run phase 1 first" }
    $gamePid = [int](Get-Content $PidFile -Raw).Trim()
    $proc = Get-Process -Id $gamePid -ErrorAction SilentlyContinue
    if (-not $proc) { throw "pid $gamePid is not running - rerun phase 1" }
    "attached to pid $gamePid"

    [W72]::PidWanted = [uint32]$gamePid
    $h = [W72]::FindGameWindow()
    if ($h -eq [IntPtr]::Zero) { throw 'window not found for that pid' }
    "window: $h"

    [W72]::ShowWindow($h, 9) | Out-Null
    [W72]::SetForegroundWindow($h) | Out-Null
    Start-Sleep -Milliseconds 700

    $logPath = Get-LogPath $proc.Path
    "log: $logPath"

    "clicking client y=$Y"
    [W72]::ClickClient($h, 300, $Y) | Out-Null
    Start-Sleep -Seconds 2

    $after = Join-Path $SW "$Tag`_c_after_click.png"
    if (-not [W72]::Capture($h, $after)) { throw 'capture after the click failed' }
    "after click: $after"

    $lines = Read-Log $logPath
    'log, menu pages:'
    Show-MenuPages $lines

    $lastPage = ($lines | Where-Object { $_ -match 'menu page=' } | Select-Object -Last 1)
    ''
    if ($lastPage -match 'EGNMenuPage::MainMenu') {
        'VERDICT: LEFT THE PAGE - the last menu page line is MainMenu. Back is reachable by mouse.'
    } elseif ($lastPage -match 'EGNMenuPage::Settings') {
        'VERDICT: STILL ON SETTINGS - the click did not hit Back. Try another y.'
    } else {
        'VERDICT: INCONCLUSIVE - no menu page= line after the click.'
    }

    $proc | Stop-Process -Force
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
    exit 0
}

throw '-Phase must be 1 or 2'
