# w81_hud.ps1 -- photograph the night HUD in a packaged process and prove it is real.
#
# WHY. A HUD that "compiles and is created" is exactly the facade this project has
# shipped twice (the settings page with no way back, the calibration screen with
# its text clipped off the left edge - AGENTS.md 4.1). UI_SPEC.md 8 is explicit
# that a UMG HUD only exists in PIE or a packaged run, never in a viewport
# screenshot. So this harness drives the shipped Development build with real
# SendInput, then captures the frames where the clock and the objective line are
# supposed to be, and greps the log for the three lines that prove the chain:
#
#   [GNLog] hud widget added zorder=10 clock_opacity=...
#   [GNHud] clock 00:00            (one per hour change)
#   [GNLog] hud objective revealed elapsed_s=...
#
# Timeline: driven by the log, not by wall clock. Two waits, in order:
#
#   1. [GNLog] hud objective deferred reason=cutscene-playing
#      -> c_deferred: the 8 s floor has passed and the line is NOT up, because
#         `CS_01_Gate` is still running. This frame is the fix; the defect it
#         replaces is `_staging/w84_a_reveal.png`, where the same line was
#         already on screen over the cutscene's last shot.
#
#   2. [GNLog] hud objective revealed elapsed_s=...
#      -> a_reveal  ~0.8 s in   the line is up, on the player camera
#         b_hold    ~1.9 s in   full opacity hold (0.6..3.4)
#         c_fade    ~3.6 s in   inside the 0.6 s fade-out
#         d_gone    ~6.8 s in   the line must be GONE - the "never a persistent
#                               tracker" proof (UI_SPEC.md 5.2)
# Fixed wall-clock offsets were tried first and every frame landed after the
# line had already expired; see the note above the capture block.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [string]$Tag = 'w81',
    [int]$PlayY = 151
)

$ErrorActionPreference = 'Stop'
$SW = 'E:\GNight\_staging'
$Run = Join-Path $SW 'w77_run.ps1'
$Log = Join-Path $SW ($Tag + '_run.log')
$Stable = Join-Path $SW ($Tag + '_hud.log')

# ---------------------------------------------------------------------------
# IN-PROCESS CAPTURE, because spawning a second PowerShell costs 2-4 s per frame.
#
# The first two runs shelled out to w75_probe.ps1 once for the tap and once for
# the shot. That is ~1 s of PowerShell startup per call, so a frame requested
# 0.3 s after the reveal line landed 2-4 s later - outside the objective line's
# 4 s life. Two runs photographed clock 00:13 and 00:20 and never saw the line,
# while their logs said it had been shown at elapsed 8.004 s. The gate was
# reporting on the wrong seconds and looked like a pass.
#
# The type below is a COPY of w75_probe.ps1:31-90 (same DllImports, same
# GetClientRect + PrintWindow path). Duplicated rather than factored out on
# purpose: w75_probe.ps1 is invoked by name from w77_run.ps1's walk and back
# phases, and refactoring a shared probe to save 50 lines here would put three
# other harnesses at risk.
# ---------------------------------------------------------------------------
Add-Type -AssemblyName System.Drawing
if (-not ('W75P' -as [type])) {
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

public class W75P {
    [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, IntPtr dwExtraInfo);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }

    public static void Down(byte vk) { keybd_event(vk, 0, 0, IntPtr.Zero); }
    public static void Up(byte vk) { keybd_event(vk, 0, 2, IntPtr.Zero); }
    public static void Tap(byte vk) { Down(vk); System.Threading.Thread.Sleep(60); Up(vk); }

    public static IntPtr Find(string title) {
        IntPtr best = IntPtr.Zero;
        foreach (System.Diagnostics.Process p in System.Diagnostics.Process.GetProcesses()) {
            if (p.MainWindowHandle == IntPtr.Zero) continue;
            string t = p.MainWindowTitle;
            if (string.IsNullOrEmpty(t)) continue;
            if (t.IndexOf(title, StringComparison.OrdinalIgnoreCase) >= 0) { best = p.MainWindowHandle; break; }
        }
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
}
'@
}

$script:HudWindow = [IntPtr]::Zero

function Capture([string]$path) {
    if ($script:HudWindow -eq [IntPtr]::Zero) {
        $script:HudWindow = [W75P]::Find('Nightwithgrandpa')
    }
    if ($script:HudWindow -eq [IntPtr]::Zero) { "shot FAILED: window not found"; return }

    # Tap the console key first: the Development build's ~ console overlays the
    # frame. (Same tap w75_probe.ps1 -Shot performs.)
    [W75P]::Tap(0xC0)
    Start-Sleep -Milliseconds 120

    $full = [System.IO.Path]::GetFullPath($path)
    $r = [W75P]::Capture($script:HudWindow, $full)
    # SECOND shot, 250 ms later, overwriting the first. PrintWindow against a
    # present-in-progress buffer tears the occasional frame: 2 of the 5 frames in
    # the w86 run came back with a horizontal seam and a stale dark band (a
    # partial composition, not a lighting change - the same view was correctly
    # exposed 1 s earlier). A torn frame is not evidence, so take the later
    # present rather than explain the seam.
    Start-Sleep -Milliseconds 250
    $again = [W75P]::Capture($script:HudWindow, $full)
    if (-not $again) { Start-Sleep -Milliseconds 250; $again = [W75P]::Capture($script:HudWindow, $full) }
    if ($again) { $r = $again }
    if ($r) { "shot: $path" } else { "shot FAILED: $path" }
}

& powershell -NoProfile -ExecutionPolicy Bypass -File $Run -Phase launch -Tag $Tag
if ($LASTEXITCODE -ne 0) { "LAUNCH FAILED exit=$LASTEXITCODE"; exit 2 }

& powershell -NoProfile -ExecutionPolicy Bypass -File $Run -Phase play -Y $PlayY -Tag $Tag
if ($LASTEXITCODE -ne 0) { "PLAY FAILED exit=$LASTEXITCODE"; exit 3 }

# ---------------------------------------------------------------------------
# CAPTURE OFF THE LOG, NOT OFF THE WALL CLOCK.
#
# The first attempt used fixed offsets (+4/+9/+11/+13 s after the click) and
# every frame landed AFTER the objective line's 4 s life: the play phase itself
# costs ~5 s, so "+4 s" was already clock 00:12 while the line lived 00:07-00:11.
# The result was four clock-only frames - a gate that looked green and had
# photographed the wrong seconds. The reveal announces itself in the log
# (`[GNLog] hud objective revealed elapsed_s=...`), so the instrument now waits
# for that line and shoots the window it names.
# ---------------------------------------------------------------------------
function Wait-ForLogMatch([string]$pattern, [int]$timeoutSeconds) {
    $deadline = (Get-Date).AddSeconds($timeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        Start-Sleep -Milliseconds 300
        try {
            $tmp = Join-Path $env:TEMP ("w81_" + [guid]::NewGuid().ToString('N') + '.log')
            Copy-Item $Log $tmp -Force -ErrorAction Stop
            $text = [System.IO.File]::ReadAllText($tmp)
            Remove-Item $tmp -Force -ErrorAction SilentlyContinue
            if ($text -match $pattern) { return $true }
        } catch { }
    }
    return $false
}

$deferred = Wait-ForLogMatch 'hud objective deferred reason=cutscene-playing' 120
if ($deferred) {
    # The proof of the fix, and the frame the defect used to occupy: the delay
    # has elapsed, the cutscene is still running, and the line is NOT there.
    "deferral line seen at $(Get-Date -Format HH:mm:ss.fff) - capturing the cutscene with no line"
    Start-Sleep -Milliseconds 150
    Capture (Join-Path $SW ($Tag + '_c_deferred.png'))
}
else {
    "no deferral line (the cutscene ended inside the minimum delay) - skipping that frame"
}

$revealed = Wait-ForLogMatch 'hud objective revealed' 180
if (-not $revealed) {
    "NO REVEAL LINE within 180 s - the objective line never came up."
    "This is a FAILED render gate, not a slow machine: nothing was photographed."
    & powershell -NoProfile -ExecutionPolicy Bypass -File $Run -Phase kill -Tag $Tag | Out-Null
    exit 4
}

"reveal line seen at $(Get-Date -Format HH:mm:ss.fff) - shooting the 4 s window"
# The poll detects the reveal within 300 ms, so a 400 ms settle puts the first
# frame ~0.7-0.9 s into the line - past the 0.6 s fade-in, inside the 2.8 s hold,
# which is the state the eyes gate has to judge. In-process capture then costs
# ~200 ms per frame instead of 1-2 s, so the whole set fits inside the 4 s life.
Start-Sleep -Milliseconds 400
Capture (Join-Path $SW ($Tag + '_a_reveal.png'))     # ~0.8 s in: full opacity
Start-Sleep -Milliseconds 900
Capture (Join-Path $SW ($Tag + '_b_hold.png'))       # ~1.9 s in: full hold
Start-Sleep -Milliseconds 1500
Capture (Join-Path $SW ($Tag + '_c_fade.png'))       # ~3.6 s in: fading out
Start-Sleep -Seconds 3
Capture (Join-Path $SW ($Tag + '_d_gone.png'))       # ~6.8 s in: must be cleared

# Copy before the kill: the abslog is truncated on the next launch.
for ($i = 0; $i -lt 20; $i++) {
    try {
        Copy-Item $Log $Stable -Force -ErrorAction Stop
        break
    } catch { Start-Sleep -Milliseconds 250 }
}

$L = [System.IO.File]::ReadAllLines($Stable)
"stable log: $Stable  ($($L.Count) lines)"
"== hud lines =="
for ($i = 0; $i -lt $L.Count; $i++) {
    if ($L[$i] -match 'hud widget|hud objective|\[GNHud\]') {
        "  :$($i+1)  " + ($L[$i] -replace '^.*?\]\s*', '')
    }
}
"== night lines =="
for ($i = 0; $i -lt $L.Count; $i++) {
    if ($L[$i] -match 'night terminal|night survived|playerstart SELECTED') {
        "  :$($i+1)  " + ($L[$i] -replace '^.*?\[GNLog\]\s*', '')
    }
}

& powershell -NoProfile -ExecutionPolicy Bypass -File $Run -Phase kill -Tag $Tag | Out-Null
"done"
