# w12_packaged_proof.ps1 -- packaged proof of the MetaSound seam, one phase per invocation.
#
# WHAT IT PROVES, and why it needs real input. The seam logs its decision ONCE per epoch
# through LogGNLog:
#   [GNLog] metasound family=Footstep asset='MS_GN_Footstep' declared_by_graph=3 ... usable=1   <- branch A (graph live)
#   [GNLog] metasound missing family=Footstep asset='MS_GN_Footstep' path='...' -- falling back
#                                                                                   <- branch B (asset absent)
#   [GNLog] metasound play family=Footstep asset='MS_GN_Footstep' gain_db=... pitch=...
# A packaged Shipping build compiles logging out, so the proof runs against the DEVELOPMENT
# archive. The probe fires on the first PlaySurfaceStep call, which requires the player to
# WALK; a click alone proves nothing. So: click Play, wait for the night, hold W for ~2.5 s.
#
# input.exe note: keybd_event goes through the input queue of the foreground window; the
# game must be foreground (SetForegroundWindow, ShowWindow SW_RESTORE), as in w73.
#
# PHASES
#   -Phase 1 [-PlayY n]      launch, capture front end, click Play at PlayY (default 271),
#                            wait -NightWait s, capture night, hold W, capture after-walk,
#                            print the MetaSound lines and a branch verdict; process STOPPED.
#   -Phase 2                 attach to the pid file, capture, stop the process.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [string]$Exe = '',
    [int]$Phase = 1,
    [int]$PlayY = 271,
    [int]$NightWait = 25,
    [string]$Tag = 'w12a',
    [string]$Activate = 'enter',
    [string]$ExtraArgs = '-windowed -ResX=1280 -ResY=720 -LogCmds="LogGNLog Verbose"'
)

$ErrorActionPreference = 'Stop'
$SW = 'E:\GNight\_staging\roadmap\w12'
$PidFile = Join-Path $SW "$Tag`_pid.txt"

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class W12 {
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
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

    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);
    [DllImport("user32.dll")] public static extern IntPtr SetFocus(IntPtr h);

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

    public static bool ForceForeground(IntPtr h) {
        // ALT tap satisfies the foreground-input rule; AttachThreadInput covers the rest.
        keybd_event(0x12, 0, 0, UIntPtr.Zero);
        System.Threading.Thread.Sleep(60);
        keybd_event(0x12, 0, 2, UIntPtr.Zero);
        System.Threading.Thread.Sleep(80);
        uint fgPid;
        uint fgThread = GetWindowThreadProcessId(GetForegroundWindow(), out fgPid);
        uint myThread = GetCurrentThreadId();
        AttachThreadInput(myThread, fgThread, true);
        ShowWindow(h, 9);
        bool ok = SetForegroundWindow(h);
        if (!ok) { SwitchToThisWindow(h, true); ok = (GetForegroundWindow() == h); }
        SetFocus(h);
        AttachThreadInput(myThread, fgThread, false);
        return ok;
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

    public static void PressKey(byte vk) {
        keybd_event(vk, 0, 0, UIntPtr.Zero);
        System.Threading.Thread.Sleep(60);
        keybd_event(vk, 0, 2, UIntPtr.Zero);
    }

    public static void HoldKey(byte vk, int ms) {
        keybd_event(vk, 0, 0, UIntPtr.Zero);
        System.Threading.Thread.Sleep(60);
        System.Threading.Thread.Sleep(ms);
        keybd_event(vk, 0, 2, UIntPtr.Zero);
    }
}
"@

function Get-LogPath([string]$exe) {
    # <archive>\Windows\NightWithGrandpa\Binaries\Win64\<exe> -> THREE levels up, then Saved\Logs.
    # NOTE: this is correct only when the BINARIES exe is launched directly. Launching the
    # outer Windows\GrandpaNight.exe launcher spawns a child whose windows belong to a
    # different pid (and leaves an orphan when the launcher is killed - measured 2026-12-10:
    # the Shipping smoke's child held 7.4 GB of VRAM for 40 min and OOM'd the next launch).
    $game = Split-Path (Split-Path (Split-Path $exe))
    return Join-Path $game 'Saved\Logs\NightWithGrandpa.log'
}

function Stop-Tree([int]$processId) {
    # The game may spawn helpers; kill the tree, never just the root.
    # NOTE: the parameter must NOT be named $pid - that is PowerShell's read-only automatic variable.
    & taskkill.exe /PID $processId /T /F | Out-Null
}

function Read-Log([string]$path) {
    for ($i = 0; $i -lt 20; $i++) {
        try {
            $tmp = Join-Path $env:TEMP ("w12_log_" + [guid]::NewGuid().ToString('N') + '.log')
            Copy-Item $path $tmp -Force -ErrorAction Stop
            $lines = [System.IO.File]::ReadAllLines($tmp)
            Remove-Item $tmp -Force -ErrorAction SilentlyContinue
            return $lines
        } catch { Start-Sleep -Milliseconds 250 }
    }
    throw "could not read $path after 20 attempts - a verdict from here would be built on nothing"
}

function Show-MetaLines([string[]]$lines) {
    $hits = @($lines | Where-Object { $_ -match 'metasound |metasound missing|metasound play|step ' })
    if ($hits.Count -eq 0) { '    (no metasound / step line at all)' }
    foreach ($h in ($hits | Select-Object -Last 14)) { '    ' + ($h -replace '^.*\[GNLog\]\s*', '') }
}

if ($Phase -eq 1) {

    if (-not $Exe) { throw '-Exe is required for phase 1' }
    if (-not (Test-Path $Exe)) { throw "exe not found: $Exe" }
    $logPath = Get-LogPath $Exe
    "exe: $Exe"
    "log: $logPath"

    $proc = Start-Process -FilePath $Exe -ArgumentList $ExtraArgs -WorkingDirectory (Split-Path $Exe) -PassThru
    "pid: $($proc.Id)"
    [W12]::PidWanted = [uint32]$proc.Id

    $h = [IntPtr]::Zero
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep -Milliseconds 500
        $h = [W12]::FindGameWindow()
        if ($h -ne [IntPtr]::Zero) { break }
    }
    if ($h -eq [IntPtr]::Zero) { $proc | Stop-Process -Force; throw 'no game window appeared within 60 s' }
    "window: $h  client: $([W12]::ClientSize($h))"
    Start-Sleep -Seconds 4

    $forced = [W12]::ForceForeground($h)
    $isFg = [bool]([W12]::GetForegroundWindow() -eq $h)
    "foreground forced=$forced game_foreground=$isFg"
    Start-Sleep -Milliseconds 700

    $menu = Join-Path $SW "$Tag`_a_menu.png"
    if (-not [W12]::Capture($h, $menu)) { throw 'capture of the front end failed' }
    "front end: $menu"

    if ($Activate -eq 'click') {
        "clicking Play at client y=$PlayY"
        [W12]::ClickClient($h, 300, $PlayY) | Out-Null
    } else {
        'pressing Enter on the focused Play row'
        [W12]::PressKey(0x0D)
    }
    Start-Sleep -Seconds ($NightWait)

    $night = Join-Path $SW "$Tag`_b_night.png"
    if (-not [W12]::Capture($h, $night)) { throw 'capture of the night failed' }
    "night: $night"

    "holding W for 2500 ms"
    [W12]::HoldKey(0x57, 2500)
    Start-Sleep -Milliseconds 1500

    $walk = Join-Path $SW "$Tag`_c_walk.png"
    if (-not [W12]::Capture($h, $walk)) { throw 'capture after the walk failed' }
    "after walk: $walk"

    $lines = Read-Log $logPath
    'log, metasound / step lines:'
    Show-MetaLines $lines

    $probe = @($lines | Where-Object { $_ -match 'metasound family=Footstep' })
    $missing = @($lines | Where-Object { $_ -match 'metasound missing family=Footstep' })
    $play = @($lines | Where-Object { $_ -match 'metasound play family=Footstep' })

    "probe lines: $($probe.Count)   missing lines: $($missing.Count)   play lines: $($play.Count)"
    if ($probe.Count -eq 1 -and $probe[0] -match 'usable=1' -and $missing.Count -eq 0) {
        'VERDICT: BRANCH A LIVE - the packed footstep graph resolved and passed its contract gate.'
    } elseif ($missing.Count -eq 1 -and $probe.Count -eq 0) {
        'VERDICT: BRANCH B FALLBACK - the asset was absent from the pak and the seam fell back once.'
    } else {
        'VERDICT: INCONCLUSIVE - read the lines above before concluding anything.'
    }

    Stop-Tree $proc.Id
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
    exit 0
}

if ($Phase -eq 2) {
    if (-not (Test-Path $PidFile)) { throw 'no pid file - run phase 1 first' }
    $gamePid = [int](Get-Content $PidFile -Raw).Trim()
    $proc = Get-Process -Id $gamePid -ErrorAction SilentlyContinue
    if ($proc) { Stop-Tree $gamePid }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
    "stopped pid $gamePid"
    exit 0
}

throw '-Phase must be 1 or 2'
