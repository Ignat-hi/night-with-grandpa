# w77_run.ps1 -- drive the packaged Development build with REAL input, and photograph
# what the player actually sees. Multi-phase on purpose: the process stays alive between
# phases, so the Play row's y can be read off the menu frame instead of guessed.
#
# WHY A NEW HARNESS. The 2026-11-02 park fix was verified with w76_run2/run4 logs, but the
# first frame of the game was never judged: it showed a flat teal surface filling the
# lower-left, which turned out to be the camera inside a conifer's branches
# (_staging/w77_art_probe.json: ZERO clearance from the spawn to AAA_Canopy_14's AABB).
# A render is the only instrument that answers "can the player see out of the spawn"
# (AGENTS.md 4.1), so this script produces those renders.
#
# Usage, one phase per invocation, same process throughout:
#   .\w77_run.ps1 -Phase launch                     -> w77_a_menu.png, pid file
#   .\w77_run.ps1 -Phase play -Y <client y>         -> w77_b_spawn.png   (first frame)
#   .\w77_run.ps1 -Phase walk -Seconds 4            -> w77_c_walk.png    (hold W)
#   .\w77_run.ps1 -Phase back -Seconds 5            -> w77_d_back.png    (hold S)
#   .\w77_run.ps1 -Phase kill                       -> log summary, process gone
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [string]$Exe = 'E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe',
    [string]$Phase = 'launch',
    [int]$Y = 0,
    [int]$Seconds = 4,
    [string]$Tag = 'w77'
)

$ErrorActionPreference = 'Stop'
$SW = 'E:\GNight\_staging'
$PidFile = Join-Path $SW 'w77_pid.txt'

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class W77R {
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
    [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, IntPtr dwExtraInfo);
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
            if (PidWanted == 0 && sb.ToString().IndexOf("NightWithGrandpa", StringComparison.OrdinalIgnoreCase) < 0) return true;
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

    public static void Down(int vk) { keybd_event((byte)vk, 0, 0, IntPtr.Zero); }
    public static void Up(int vk) { keybd_event((byte)vk, 0, 2, IntPtr.Zero); }
}
"@

function Get-LogPath([string]$exe) {
    # A STAGED build (Windows\GrandpaNight.exe + Windows\NightWithGrandpa\) writes its log
    # under Windows\NightWithGrandpa\Saved\Logs, but launching with an explicit -abslog puts
    # it here, where rotation and other sessions cannot move it. Same path both sides.
    return (Join-Path $SW ($Tag + '_run.log'))
}

function Read-LogStable([string]$path) {
    for ($i = 0; $i -lt 20; $i++) {
        try {
            $tmp = Join-Path $env:TEMP ("w77_log_" + [guid]::NewGuid().ToString('N') + '.log')
            Copy-Item $path $tmp -Force -ErrorAction Stop
            $lines = [System.IO.File]::ReadAllLines($tmp)
            Remove-Item $tmp -Force -ErrorAction SilentlyContinue
            return $lines
        } catch { Start-Sleep -Milliseconds 250 }
    }
    throw "could not read $path after 20 attempts - a count from here would be a verdict built on nothing"
}

function Get-OpenWindow([uint32]$pidWanted) {
    [W77R]::PidWanted = $pidWanted
    for ($i = 0; $i -lt 120; $i++) {
        $h = [W77R]::FindGameWindow()
        if ($h -ne [IntPtr]::Zero) { return $h }
        Start-Sleep -Milliseconds 500
    }
    return [IntPtr]::Zero
}

function Get-SavedPid() {
    if (-not (Test-Path $PidFile)) { throw "no pid file - run -Phase launch first" }
    return [uint32](Get-Content $PidFile -Raw).Trim()
}

if ($Phase -eq 'launch') {
    if (-not (Test-Path $Exe)) { throw "exe not found: $Exe" }
    Get-Process GrandpaNight, NightWithGrandpa, UnrealEditor -ErrorAction SilentlyContinue | ForEach-Object {
        try { $_.Kill() } catch { }
    }
    Start-Sleep -Seconds 4
    $still = @(Get-Process GrandpaNight, NightWithGrandpa -ErrorAction SilentlyContinue)
    if ($still.Count -ne 0) {
        # A STACK OF RUNNING INSTANCES is how three launches in a row produced one log and
        # one window: the first process kept the abslog and the largest window, so every
        # later tap went to it. Refusing here is cheaper than debugging a phantom.
        "STALE INSTANCES STILL ALIVE: $($still.Count) -- aborting"
        exit 3
    }
    $logPath = Get-LogPath $Exe
    if (Test-Path $logPath) { Remove-Item $logPath -Force -ErrorAction SilentlyContinue }
    "exe: $Exe"
    "log: $logPath"
    $proc = Start-Process -FilePath $Exe -WorkingDirectory (Split-Path $Exe) -PassThru `
        -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-log',
            ("-abslog=" + (Join-Path $SW ($Tag + '_run.log'))))
    "pid: $($proc.Id)"
    Set-Content -Path $PidFile -Value $proc.Id -Encoding ASCII
    $h = Get-OpenWindow ([uint32]$proc.Id)
    if ($h -eq [IntPtr]::Zero) { "NO WINDOW -- the build did not come up"; exit 2 }
    "window: 0x{0:X}  client {1}" -f [int64]$h, [W77R]::ClientSize($h)
    [W77R]::ShowWindow($h, 9) | Out-Null
    [W77R]::SetForegroundWindow($h) | Out-Null
    Start-Sleep -Seconds 22
    $shot = Join-Path $SW ($Tag + '_a_menu.png')
    $r = [W77R]::Capture($h, $shot)
    "shot: $r"
    exit 0
}

if ($Phase -eq 'play' -or $Phase -eq 'walk' -or $Phase -eq 'back') {
    $pidWanted = Get-SavedPid
    $h = Get-OpenWindow $pidWanted
    if ($h -eq [IntPtr]::Zero) { "NO WINDOW for pid $pidWanted"; exit 2 }
    [W77R]::SetForegroundWindow($h) | Out-Null
    $size = [W77R]::ClientSize($h)
    "window: 0x{0:X}  client {1}" -f [int64]$h, $size

    if ($Phase -eq 'play') {
        $cx = [int](([int]($size.Split('x')[0])) / 2)
        "clicking client ($cx, $Y)"
        [W77R]::ClickClient($h, $cx, $Y) | Out-Null
        Start-Sleep -Seconds 5
        $shot = Join-Path $SW ($Tag + '_b_spawn.png')
        "shot: " + [W77R]::Capture($h, $shot)
    }

    if ($Phase -eq 'walk') {
        [W77R]::Down(0x57)
        "holding W for $Seconds s"
        Start-Sleep -Seconds $Seconds
        [W77R]::Up(0x57)
        Start-Sleep -Milliseconds 400
        $shot = Join-Path $SW ($Tag + '_c_walk.png')
        "shot: " + [W77R]::Capture($h, $shot)
    }

    if ($Phase -eq 'back') {
        [W77R]::Down(0x53)
        "holding S for $Seconds s"
        Start-Sleep -Seconds $Seconds
        [W77R]::Up(0x53)
        Start-Sleep -Milliseconds 400
        $shot = Join-Path $SW ($Tag + '_d_back.png')
        "shot: " + [W77R]::Capture($h, $shot)
    }
    exit 0
}

if ($Phase -eq 'kill') {
    $pidWanted = Get-SavedPid
    $logPath = Get-LogPath $Exe
    $lines = Read-LogStable $logPath
    "log lines: $($lines.Count)"
    "== playerstart =="
    $lines | Where-Object { $_ -match 'playerstart (SELECTED|REJECTED)|pawn_fits|FindPlayerStart' } |
        Select-Object -Last 6 | ForEach-Object { '  ' + ($_ -replace '^.*\[GNLog\]\s*', '') }
    "== navmesh warnings =="
    $bad = @($lines | Where-Object { $_ -match 'NAVMESH NEEDS TO BE REBUILT|Navigation NOT building' })
    "  count=$($bad.Count)"
    $bad | Select-Object -First 3 | ForEach-Object { '  ' + $_ }
    "== player position =="
    $lines | Where-Object { $_ -match 'player=\(' } | Select-Object -First 6 |
        ForEach-Object { '  ' + ($_ -replace '^.*\[GNLog\]\s*', '') }
    "== threat =="
    $lines | Where-Object { $_ -match 'threat_nav=|chase start|threat state ->' } | Select-Object -First 6 |
        ForEach-Object { '  ' + ($_ -replace '^.*\[GNLog\]\s*', '') }
    "== night =="
    $lines | Where-Object { $_ -match 'night terminal|night survived' } | Select-Object -Last 3 |
        ForEach-Object { '  ' + ($_ -replace '^.*\[GNLog\]\s*', '') }

    Get-Process -Id $pidWanted -ErrorAction SilentlyContinue | ForEach-Object {
        try { $_.Kill() } catch { }
    }
    Get-Process NightWithGrandpa -ErrorAction SilentlyContinue | ForEach-Object {
        try { $_.Kill() } catch { }
    }
    "killed"
    exit 0
}

"unknown phase: $Phase"
exit 3
