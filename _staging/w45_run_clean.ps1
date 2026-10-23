# w45_run_clean.ps1 -- run the packaged smoke test with the desktop actually clear.
#
# WHY THIS EXISTS. Every packaged-input failure this session traced to one fact: the operator's
# maximized Firefox covers the whole 1920x1080 desktop, so the game window sits BEHIND it. Clicks
# went to the browser (WindowFromPoint at the Играть row returned MozillaWindowClass), captures
# showed whatever part of the game happened to peek through, and the "hover works, clicks don't"
# signature was Firefox receiving the press.
#
# The fix is not a cleverer input method: it is giving the game a desktop with nothing above it.
# Firefox is MINIMIZED for the duration and RESTORED in a finally block -- minimizing a maximized
# window restores to maximized, does not close tabs, and loses nothing.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'beta0',
    [int]$NightSeconds = 400,
    [string]$DefaultMapOverride = '',
    [switch]$ManualPlay,
    [string]$Script = 'E:\GNight\_staging\w45_beta_smoke.ps1'
)

Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class CW {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] public static extern IntPtr GetWindow(IntPtr h, uint cmd);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int max);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int max);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr p);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    public delegate bool EnumProc(IntPtr h, IntPtr p);
}
"@

# Find the browser that is covering the desktop. Match on class + title so this cannot minimise the
# wrong window; a miss is reported rather than silently doing nothing.
$found = @()
$cb = [CW+EnumProc]{
    param($h, $p)
    if ([CW]::IsWindowVisible($h)) {
        $cls = New-Object System.Text.StringBuilder 256
        [void][CW]::GetClassName($h, $cls, 256)
        $tit = New-Object System.Text.StringBuilder 512
        [void][CW]::GetWindowText($h, $tit, 512)
        $c = $cls.ToString(); $t = $tit.ToString()
        if ($c -eq 'MozillaWindowClass' -or $t -like '*Mozilla Firefox*') {
            $script:found += [pscustomobject]@{ Handle = $h; Class = $c; Title = $t }
        }
    }
    return $true
}
[void][CW]::EnumWindows($cb, [IntPtr]::Zero)

$minimised = @()
foreach ($w in $found) {
    if ([CW]::IsIconic($w.Handle)) { continue }
    [void][CW]::ShowWindow($w.Handle, 6)   # SW_MINIMIZE
    $minimised += $w.Handle
    Write-Output ("minimised: 0x{0:X} '{1}'" -f [int64]$w.Handle, ($w.Title -replace '[^\x20-\x7E]','?'))
}
if ($minimised.Count -eq 0) {
    Write-Output 'WARNING: no visible Firefox window was found to minimise -- the desktop may still be covered'
}
Start-Sleep -Milliseconds 800

try {
    $args_ = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $Script, '-Exe', $Exe)
    # The smoke driver takes the run parameters; the smaller probes (hover/click) take only -Exe,
    # and passing an unknown parameter to them would abort the probe before it measured anything.
    if ($Script -like '*beta_smoke*') {
        $args_ += @('-Tag', $Tag, '-NightSeconds', $NightSeconds)
        if ($DefaultMapOverride) { $args_ += @('-DefaultMapOverride', $DefaultMapOverride) }
        if ($ManualPlay) { $args_ += '-ManualPlay' }
    }
    & powershell @args_ 2>&1 | ForEach-Object { Write-Output $_ }
} finally {
    # Restore EVERY window that was minimised here, whatever happened above. A smoke test that
    # leaves the operator's browser minimised is a worse outcome than a failed smoke test.
    Start-Sleep -Milliseconds 500
    foreach ($hnd in $minimised) {
        [void][CW]::ShowWindow($hnd, 9)    # SW_RESTORE
        Write-Output ("restored: 0x{0:X} iconic={1}" -f [int64]$hnd, [CW]::IsIconic($hnd))
    }
}
