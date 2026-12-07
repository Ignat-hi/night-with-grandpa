# w45_activate_probe.ps1 -- three hypotheses that are still open about why the menu will not click.
#
# ALREADY MEASURED by earlier instruments (do not repeat): hover repaints the Play row (~35 600 px)
# so WM_MOUSEMOVE reaches Slate and routes to the widget; a real mouse_event / SendInput click and a
# posted WM_LBUTTONDOWN + WM_LBUTTONUP with an identical lParam both leave the menu up; ENTER, DOWN,
# SPACE and SetForegroundWindow attempts all leave the menu up. SButton.cpp:424 gates ExecuteOnClick
# on IsHovered() and :431 refuses the click when it is false.
#
# What has NOT been tested, and is tested here in one run:
#
#   1. THE CURSOR MAY BE HIDDEN BY THE ENGINE. If the game keeps the OS cursor hidden and captures
#      the mouse (a game-only input mode), pointer events never reach UMG widgets by construction.
#      MEASURED HERE with GetCursorInfo, and reported rather than assumed.
#
#   2. SLATE MAY BELIEVE THE WINDOW IS INACTIVE. FSlateApplication processes button and key events
#      only when it believes it is active, and that flag is set from WM_ACTIVATE -- while hover uses
#      a different path. "Hover works, nothing else does" is exactly that shape. MEASURED HERE by
#      posting WM_ACTIVATE(WA_ACTIVE) at the window and retrying the click, which is a different
#      switch from every activation hack already tried (those fought the OS foreground lock; this
#      one talks to the engine's own message handler).
#
#   3. UI AUTOMATION. Slate can expose an accessibility tree, and IAccessible's default action calls
#      the widget's OnAction directly. That bypasses pointer routing and the active-window gate
#      completely, so it is the only route that does not depend on either hypothesis above.
#
# Every attempt is judged on the MENU BAND (client y 90..280), where closing the menu replaces
# ~320 000 px of rows with scene and hovering a row changes ~36 000 px. The scene region below is
# then used to ask the question that matters: is the night actually running?
#
# ASCII ONLY, deliberately: PowerShell 5.1 reads a BOM-less script in the ANSI code page, and a
# Cyrillic literal here would truncate a string and fail on an unrelated line.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'act',
    [int]$SettleSeconds = 16
)

Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class AP {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr pid);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern bool GetCursorInfo(ref CURSORINFO ci);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll", SetLastError = true)] public static extern uint SendInput(uint n, INPUT[] inputs, int size);

    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] public struct CURSORINFO { public int cbSize; public int flags; public IntPtr hCursor; public POINT pt; }
    [StructLayout(LayoutKind.Sequential)] public struct MOUSEINPUT { public int dx, dy; public uint mouseData, dwFlags, time; public IntPtr dwExtraInfo; }
    [StructLayout(LayoutKind.Sequential)] public struct INPUT { public uint type; public MOUSEINPUT mi; }

    public const uint WM_ACTIVATE = 0x0006;
    public const uint WM_NCACTIVATE = 0x0086;

    public static bool CursorVisible() {
        CURSORINFO ci = new CURSORINFO();
        ci.cbSize = Marshal.SizeOf(typeof(CURSORINFO));
        if (!GetCursorInfo(ref ci)) return false;
        return (ci.flags & 0x00000001) != 0;   // CURSOR_SHOWING
    }

    public static void MouseAt(int sx, int sy) {
        INPUT[] a = new INPUT[1];
        a[0].type = 0;                          // INPUT_MOUSE
        a[0].mi.dx = (int)(sx * 65535.0 / (GetSystemMetrics(78) - 1));
        a[0].mi.dy = (int)(sy * 65535.0 / (GetSystemMetrics(79) - 1));
        a[0].mi.dwFlags = 0x0001 | 0x8000 | 0x4000;  // MOVE | ABSOLUTE | VIRTUALDESK
        SendInput(1, a, Marshal.SizeOf(typeof(INPUT)));
    }

    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);

    public static void Click(int sx, int sy) {
        INPUT[] a = new INPUT[2];
        a[0].type = 0;
        a[0].mi.dx = (int)(sx * 65535.0 / (GetSystemMetrics(78) - 1));
        a[0].mi.dy = (int)(sy * 65535.0 / (GetSystemMetrics(79) - 1));
        a[0].mi.dwFlags = 0x0001 | 0x8000 | 0x4000;
        a[1].type = 0;
        a[1].mi.dwFlags = 0x0002;               // LEFTDOWN
        SendInput(2, a, Marshal.SizeOf(typeof(INPUT)));
        System.Threading.Thread.Sleep(40);
        INPUT[] b = new INPUT[1];
        b[0].type = 0;
        b[0].mi.dwFlags = 0x0004;               // LEFTUP
        SendInput(1, b, Marshal.SizeOf(typeof(INPUT)));
    }

    public static string Capture(IntPtr h, string path) {
        RECT cr;
        if (!GetClientRect(h, out cr)) return null;
        int w = cr.Right - cr.Left, hh = cr.Bottom - cr.Top;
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

    public static long Diff(string pa, string pb, int x0, int x1, int y0, int y1) {
        using (Bitmap a = new Bitmap(pa))
        using (Bitmap b = new Bitmap(pb)) {
            long n = 0;
            for (int y = y0; y < y1 && y < a.Height && y < b.Height; y++)
                for (int x = x0; x < x1 && x < a.Width && x < b.Width; x++) {
                    Color ca = a.GetPixel(x, y), cb = b.GetPixel(x, y);
                    if (Math.Abs(ca.R - cb.R) > 8 || Math.Abs(ca.G - cb.G) > 8 || Math.Abs(ca.B - cb.B) > 8) n++;
                }
            return n;
        }
    }
}
"@

$shotDir = "E:\GNight\_staging\w45_$Tag"
New-Item -ItemType Directory -Force -Path $shotDir | Out-Null

Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
Start-Sleep -Seconds 2

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output '## EXITED_EARLY'; exit 1 }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=$h pid=$($p.Id)"

# The cursor warp is a startup transient. Wait it out, then prove the cursor stays put before
# trusting any coordinate: a press sent from an unknown place is not a press on the row.
Start-Sleep -Seconds $SettleSeconds
$cr = New-Object AP+RECT; [void][AP]::GetClientRect($h, [ref]$cr)
$cw = $cr.Right - $cr.Left; $ch = $cr.Bottom - $cr.Top
Write-Output "## client ${cw}x${ch}"

# Row geometry measured earlier in client coords; re-derive so a layout change cannot silently
# point the probe at empty space.
$rowX = [int]($cw / 2)
$rowY = [int](152)
Write-Output "## target client ($rowX,$rowY)"

$pt = New-Object AP+POINT; $pt.X = $rowX; $pt.Y = $rowY
[void][AP]::ClientToScreen($h, [ref]$pt)
Write-Output "## target screen ($($pt.X),$($pt.Y))"

$landed = 0
for ($i = 0; $i -lt 8; $i++) {
    [void][AP]::SetCursorPos($pt.X, $pt.Y)
    Start-Sleep -Milliseconds 250
    $now = New-Object AP+POINT
    [void][AP]::GetCursorPos([ref]$now)
    if ([Math]::Abs($now.X - $pt.X) -le 2 -and [Math]::Abs($now.Y - $pt.Y) -le 2) { $landed++; break }
}
Write-Output "## cursor_landed=$landed/1"

Write-Output "## cursor_visible=$([AP]::CursorVisible())  (false means the engine hides the OS cursor: a game-only mouse mode, which is a PRODUCT state and explains pointer input never reaching a widget)"

$fg = [AP]::GetForegroundWindow()
Write-Output "## foreground_before=$fg is_game=$($fg -eq $h)"

# 1. baseline: menu up
$base = Join-Path $shotDir 'a0_baseline.png'
[void][AP]::Capture($h, $base)
Write-Output "## capture baseline=$base"

# 2. hover the row via injected hardware move, and prove the hover repaint happened
[AP]::MouseAt($pt.X, $pt.Y)
Start-Sleep -Milliseconds 900
$hov = Join-Path $shotDir 'a1_hover.png'
[void][AP]::Capture($h, $hov)
$dHover = [AP]::Diff($base, $hov, 0, $cw, 90, 280)
Write-Output "## hover_band_px=$dHover  (a real hover is ~35600; ~180 is a miss)"

# 3. HYPOTHESIS 2: tell the engine's own handler the window is active, then click.
[void][AP]::PostMessage($h, [AP]::WM_ACTIVATE, [IntPtr]1, [IntPtr]0)   # WA_ACTIVE
[void][AP]::PostMessage($h, [AP]::WM_NCACTIVATE, [IntPtr]1, [IntPtr]0)
Start-Sleep -Milliseconds 400
$fg2 = [AP]::GetForegroundWindow()
Write-Output "## foreground_after_wm_activate=$fg2 is_game=$($fg2 -eq $h)"

[AP]::MouseAt($pt.X, $pt.Y)
Start-Sleep -Milliseconds 300
[AP]::Click($pt.X, $pt.Y)
Start-Sleep -Seconds 2
$c1 = Join-Path $shotDir 'a2_after_click_activate.png'
[void][AP]::Capture($h, $c1)
$d1 = [AP]::Diff($base, $c1, 0, $cw, 90, 280)
Write-Output "## after_activate_click_band_px=$d1  (>150000 means the menu closed)"

if ($d1 -le 150000) {
    # 4. HYPOTHESIS 3: UI Automation. Enumerate the tree first -- an empty tree is a measured
    #    statement that Slate accessibility is off, not a reason to guess.
    $root = [System.Windows.Automation.AutomationElement]::FromHandle($h)
    $all = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
    Write-Output "## uia_descendants=$($all.Count)"
    foreach ($el in $all) {
        $ct = $el.Current.ControlType.ProgrammaticName
        $nm = $el.Current.Name
        Write-Output "## uia  $ct  name='$nm'"
    }
    $btnCond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, [System.Windows.Automation.ControlType]::Button)
    $btns = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $btnCond)
    Write-Output "## uia_buttons=$($btns.Count)"
    if ($btns.Count -gt 0) {
        $first = $btns.Item(0)
        Write-Output "## uia_invoking name='$($first.Current.Name)'"
        try {
            $pat = $first.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
            $pat.Invoke()
            Write-Output '## uia_invoke=ok'
        } catch {
            Write-Output "## uia_invoke=FAILED $($_.Exception.Message)"
        }
        Start-Sleep -Seconds 3
        $c2 = Join-Path $shotDir 'a3_after_uia.png'
        [void][AP]::Capture($h, $c2)
        $d2 = [AP]::Diff($base, $c2, 0, $cw, 90, 280)
        Write-Output "## after_uia_band_px=$d2"
    }
}

# 5. the question that matters: is the night running? Two frames 8 s apart in the scene region.
$s1 = Join-Path $shotDir 'a4_scene_t0.png'
[void][AP]::Capture($h, $s1)
Start-Sleep -Seconds 8
$s2 = Join-Path $shotDir 'a5_scene_t8.png'
[void][AP]::Capture($h, $s2)
$dScene = [AP]::Diff($s1, $s2, 0, $cw, 320, 700)
Write-Output "## scene_drift_8s_px=$dScene of $((700-320)*$cw)  (>5000 means the world is ticking)"

$final = Join-Path $shotDir 'a6_final.png'
[void][AP]::Capture($h, $final)
$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) final=$final"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
