# w53_packaged_settings.ps1 -- reach the SETTINGS page inside a packaged archive, photograph it,
# scroll it, and leave it.
#
# WHY THIS EXISTS. The settings page has only ever been photographed through FWidgetRenderer,
# which is a Slate widget renderer inside the editor, not the game's real UI pass. That blind spot
# is already documented twice in this project: a 720p FWidgetRenderer capture hid every row
# appended to the end of the page (including Back), and FWidgetRenderer returns a byte-identical
# capture whether a ScrollBox scrollbar is visible or not (audit P2-5). A packaged process settles
# both questions with pixels.
#
# The click instrument is the one that never lied in this project (w45_beta_driver.ps1:7-13): a
# pointer that is really on a menu row repaints ~35 000 px of the menu band, a pointer that misses
# repaints a few hundred. So nothing here presses until the hover is measured, and nothing is
# believed afterwards unless the frame actually changed.
#
# Outputs: _staging\w53_<Tag>_*.png and a transcript in _staging\w53_packaged_settings.txt.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'dev',
    [int]$NightSeconds = 60
)

$ErrorActionPreference = 'Stop'
$SW = 'E:\GNight\_staging'

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class W53D {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
    [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, UIntPtr e);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr extra);
    [DllImport("user32.dll")] public static extern IntPtr GetDC(IntPtr h);
    [DllImport("user32.dll")] public static extern IntPtr GetWindowDC(IntPtr h);
    [DllImport("user32.dll")] public static extern int ReleaseDC(IntPtr h, IntPtr dc);
    [DllImport("gdi32.dll")] public static extern bool BitBlt(IntPtr dst, int x, int y, int w, int h, IntPtr src, int sx, int sy, uint rop);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }

    // MEASURED 2026-10-26: Process.MainWindowHandle can stay [IntPtr]::Zero for two minutes while
    // the process owns a visible top-level window, which cost one whole packaged run here ("ABORT:
    // no game window", with the game up at (312,125)-(1608,884)). Same fix as w45_beta_driver.ps1:
    // enumerate the window manager, match a NightWithGrandpa title owned by a GrandpaNight process,
    // break ties on area.
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, IntPtr l);
    public delegate bool EnumWindowsProc(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern int GetWindowTextLength(IntPtr h);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, System.Text.StringBuilder s, int n);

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
            bool ours = false;
            try { ours = System.Diagnostics.Process.GetProcessById((int)pid).ProcessName.StartsWith("GrandpaNight", StringComparison.OrdinalIgnoreCase); }
            catch { ours = false; }
            if (!ours) return true;
            RECT r;
            if (!GetWindowRect(h, out r)) return true;
            int area = (r.Right - r.Left) * (r.Bottom - r.Top);
            if (area > bestArea) { bestArea = area; best = h; }
            return true;
        }, IntPtr.Zero);
        return best;
    }

    // WHY THE RETRY IS LOAD-BEARING: PrintWindow with PW_RENDERFULLCONTENT returns false
    // intermittently on a D3D12 flip-model swapchain. The first capture of a run succeeds and a
    // capture 400 ms later can fail, with no state change in between - measured on this run, where
    // the menu frame saved and the very next frame returned null and crashed the diff. A null
    // capture must never be compared (that is a zero from a broken instrument, not a miss), so:
    // four PrintWindow attempts, then a BitBlt from the client DC, which works while the window is
    // on screen - and if both fail, null, which every caller must handle explicitly.
    public static string Capture(IntPtr h, string path) {
        RECT cr; RECT wr;
        if (!GetClientRect(h, out cr) || !GetWindowRect(h, out wr)) return null;
        // ⛔ THE BITMAP MUST BE THE WINDOW, NOT THE CLIENT. PrintWindow paints the whole window -
        // frame and title bar included - into whatever DC you hand it, so sizing the bitmap to
        // GetClientRect() both adds a title bar at the top and silently drops the bottom strip of
        // the client area. Measured the hard way on this run: a 1280x720 client produced an image
        // whose y=212 is the third menu row, because image y = client y + the frame height. A click
        // placed from that image landed on "Выход" and the log said `menu quit requested`.
        int w = wr.Right - wr.Left, hh = wr.Bottom - wr.Top;
        if (w <= 0 || hh <= 0) return null;
        for (int attempt = 0; attempt < 4; attempt++) {
            using (Bitmap bmp = new Bitmap(w, hh, PixelFormat.Format32bppArgb)) {
                using (Graphics g = Graphics.FromImage(bmp)) {
                    IntPtr hdc = g.GetHdc();
                    bool ok = PrintWindow(h, hdc, 2);
                    g.ReleaseHdc(hdc);
                    if (ok) { bmp.Save(path, ImageFormat.Png); return path; }
                }
            }
            System.Threading.Thread.Sleep(220);
        }
        using (Bitmap bmp = new Bitmap(w, hh, PixelFormat.Format32bppArgb)) {
            using (Graphics g = Graphics.FromImage(bmp)) {
                IntPtr hdc = g.GetHdc();
                IntPtr src = GetWindowDC(h);
                bool ok = src != IntPtr.Zero && BitBlt(hdc, 0, 0, w, hh, src, 0, 0, 0x00CC0020);
                if (src != IntPtr.Zero) ReleaseDC(h, src);
                g.ReleaseHdc(hdc);
                if (!ok) return null;
            }
            bmp.Save(path, ImageFormat.Png);
        }
        return path;
    }

    // How far the client area sits below the top of the window frame, i.e. the number to SUBTRACT
    // from an image y to get a client y for SetCursorPos. ClientToScreen is what makes this a
    // measurement rather than an assumption about the title bar being 39 px.
    public static int ClientOffsetY(IntPtr h) {
        RECT wr;
        if (!GetWindowRect(h, out wr)) return 0;
        POINT p; p.X = 0; p.Y = 0;
        ClientToScreen(h, ref p);
        return p.Y - wr.Top;
    }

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

    // Row bands, found by the only property a menu row and a backdrop reliably differ in: a row is
    // a slab of text, so its bright-pixel count per scanline is an order of magnitude above the
    // scene behind it. Returns "y0-y1;y0-y1;..." for the bands over a small threshold, so the
    // script never has to hard-code where a row is - which is exactly how the earlier driver's
    // 152 px guess had to be re-probed on every run.
    public static string BrightBands(string path, int x0, int x1, int y0, int y1, int minBright, int minRun) {
        using (Bitmap b = new Bitmap(path)) {
            int w = b.Width, h = b.Height;
            if (x1 > w) x1 = w; if (y1 > h) y1 = h;
            BitmapData d = b.LockBits(new Rectangle(0, 0, w, h), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            int stride = d.Stride;
            byte[] p = new byte[stride * h];
            Marshal.Copy(d.Scan0, p, 0, p.Length);
            b.UnlockBits(d);
            System.Text.StringBuilder sb = new System.Text.StringBuilder();
            int runStart = -1;
            for (int y = y0; y < y1; y++) {
                int row = y * stride; int bright = 0;
                for (int x = x0; x < x1; x++) {
                    int i = row + x * 4;
                    if ((p[i] + p[i+1] + p[i+2]) / 3 > 150) bright++;
                }
                bool On = bright >= minBright;
                if (On && runStart < 0) runStart = y;
                if (!On && runStart >= 0) {
                    if (y - runStart >= minRun) { if (sb.Length > 0) sb.Append(";"); sb.Append(runStart).Append("-").Append(y - 1); }
                    runStart = -1;
                }
            }
            if (runStart >= 0 && (y1 - runStart) >= minRun) { if (sb.Length > 0) sb.Append(";"); sb.Append(runStart).Append("-").Append(y1 - 1); }
            return sb.ToString();
        }
    }

    public static void Wheel(int notches) {
        // WHEEL_DELTA is 120. One call per notch, because some widgets coalesce a large delta.
        int dir = notches > 0 ? 1 : -1;
        for (int i = 0; i < Math.Abs(notches); i++) {
            mouse_event(0x0800, 0, 0, unchecked((uint)(dir * 120)), UIntPtr.Zero);
            System.Threading.Thread.Sleep(90);
        }
    }
}
"@

# ⛔ NOT Write-Output. A diagnostic written to the pipeline becomes part of the CALLING
# function's return value: Click-Verified returned an array of its own log lines, `-not` on a
# non-empty array is false, so every failed click was read as a success and every message was
# swallowed by the condition that consumed it. Measured twice on this run before it was seen:
# "after settings press y=212: whole-band diff=System.Object[] px". Console output is not part
# of the pipeline, so a function's return value stays exactly what it returns.
function Say($m) { [Console]::WriteLine([string]$m) }
function Shot([IntPtr]$h, [string]$name) {
    $p = "$SW\w53_$Tag`_$name.png"
    for ($i = 0; $i -lt 3; $i++) {
        $r = [W53D]::Capture($h, $p)
        if ($r) { return $r }
        Start-Sleep -Milliseconds 300
    }
    Say "  WARNING: could not capture '$name' (PrintWindow and BitBlt both failed)"
    return $null
}
function SafeDiff([string]$a, [string]$b, [int]$x0, [int]$x1, [int]$y0, [int]$y1) {
    if (-not $a -or -not $b) { return -1 }
    foreach ($q in @($a, $b)) {
        if (-not (Test-Path -LiteralPath $q)) {
            Say ("  SAFEDIFF: not an existing file, so no verdict is possible: [{0}]" -f $q)
            return -1
        }
    }
    return [W53D]::Diff($a, $b, $x0, $x1, $y0, $y1)
}

function Get-Foreground([IntPtr]$h) {
    if ([W53D]::GetForegroundWindow() -eq $h) { return $true }
    [W53D]::SwitchToThisWindow($h, $true)
    Start-Sleep -Milliseconds 600
    if ([W53D]::GetForegroundWindow() -eq $h) { return $true }
    [void][W53D]::SetForegroundWindow($h)
    Start-Sleep -Milliseconds 400
    if ([W53D]::GetForegroundWindow() -eq $h) { return $true }
    [void][W53D]::ShowWindow($h, 6); Start-Sleep -Milliseconds 600
    [void][W53D]::ShowWindow($h, 9); Start-Sleep -Milliseconds 700
    return ([W53D]::GetForegroundWindow() -eq $h)
}

function Place-At([IntPtr]$h, [int]$x, [int]$y, [int]$ox, [int]$oy) {
    for ($t = 0; $t -lt 20; $t++) {
        [void][W53D]::SetCursorPos($ox + $x, $oy + $y)
        Start-Sleep -Milliseconds 130
        $cp = New-Object W53D+POINT
        [void][W53D]::GetCursorPos([ref]$cp)
        if (($cp.X - $ox) -eq $x -and ($cp.Y - $oy) -eq $y) { return $true }
    }
    return $false
}

function Click-Verified([IntPtr]$h, [string]$parkedRef, [int]$y, [int]$ox, [int]$oy, [string]$label) {
    # $y arrives in IMAGE coordinates (that is where it was read from); the pointer needs CLIENT
    # coordinates, so the frame offset is subtracted here, once, for every caller.
    $cy = $y - $script:offY
    if (-not (Place-At $h 400 $cy $ox $oy)) { Say "  $label image_y=$y client_y=$cy : cursor would not stay -- skipped"; return $false }
    Start-Sleep -Milliseconds 420
    $hover = Shot $h "hover_$label"
    Say ("  DEBUG ref=[{0}] hover=[{1}] typeof={2}" -f $parkedRef, $hover, $(if ($null -eq $hover) { 'null' } else { $hover.GetType().Name }))
    $hp = (SafeDiff $parkedRef $hover 40 1250 60 780)
    Say ("  $label y={0}: hover repaint={1} px" -f $y, $hp)
    if ($hp -lt 4000) { return $false }
    [W53D]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
    [W53D]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Seconds 2
    return $true
}

$transcript = "$SW\w53_packaged_settings.txt"
if (Test-Path $transcript) { Remove-Item $transcript -Force }

try {
    Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
    Start-Sleep -Seconds 2

    Say "launch: $Exe -windowed -ResX=1280 -ResY=720 -nosplash"
    $p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
    $h = [IntPtr]::Zero
    for ($i = 0; $i -lt 120; $i++) {
        Start-Sleep -Seconds 1
        $p.Refresh()
        if ($p.HasExited) { Say "EXITED_EARLY code=$($p.ExitCode) after ${i}s"; break }
        if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
    }
    if ($h -eq [IntPtr]::Zero) {
        # Not "no window" until the window manager has been asked: MainWindowHandle can read zero
        # while a visible window exists (measured this session).
        for ($k = 0; $k -lt 60; $k++) {
            $cand = [W53D]::FindGameWindow()
            if ($cand -ne [IntPtr]::Zero) { $h = $cand; Say "window=$h from EnumWindows after MainWindowHandle read 0 for ${i}s"; break }
            Start-Sleep -Seconds 1
        }
    }
    if ($h -eq [IntPtr]::Zero) { Say 'ABORT: no game window'; exit 2 }
    Say "window=$h waited=${i}s title='$($p.MainWindowTitle)'"
    Start-Sleep -Seconds 12
    $fg = Get-Foreground $h
    Say "foreground=$fg"

    $o = New-Object W53D+POINT; $o.X = 0; $o.Y = 0
    [void][W53D]::ClientToScreen($h, [ref]$o)
    Say "client origin=($($o.X),$($o.Y))"
    # ⛔ IMAGE y IS NOT CLIENT y. The capture is the whole window (frame included), so every y read
    # off a PNG sits $offY pixels lower than the same place in SetCursorPos coordinates. Skipping
    # this is what made a click on the settings row land on "Выход": the log said
    # `menu quit requested` and the process exited cleanly, which reads exactly like a crash.
    $script:offY = [W53D]::ClientOffsetY($h)
    Say "window-frame offset: image y = client y + $script:offY"

    $menu = Shot $h 'menu'
    Say "menu screenshot: $menu"
    Say ("menu row bands (bright run >= 8 px, >= 6 px tall): " + [W53D]::BrightBands($menu, 40, 1250, 60, 780, 8, 6))

    # Park the pointer off the menu so every later comparison starts from the same frame.
    [void][W53D]::SetCursorPos(20, 20)
    Start-Sleep -Milliseconds 450
    $parked = Shot $h 'ref_parked'

    # --- 1. open Settings ---------------------------------------------------------------------
    # Candidate y values sit on the SECOND menu row. Measured from this run's own capture
    # (_staging\w53_dev_menu.png): Играть ≈181, Настройки ≈212, Выход ≈246 in a 720 client.
    # The hover test still decides - a miss costs 400 ms and nothing else.
    $opened = $false
    foreach ($cand in @(212, 210, 214, 218, 206)) {
        $fg = Get-Foreground $h
        [void][W53D]::SetCursorPos(20, 20); Start-Sleep -Milliseconds 350
        $parked = Shot $h 'ref_parked'
        if (-not (Click-Verified $h $parked $cand $o.X $o.Y "settings")) { continue }
        $after = Shot $h "after_settings_y$cand"
        $changed = (SafeDiff $parked $after 40 1250 60 780)
        Say ("  after settings press y={0}: whole-band diff={1} px" -f $cand, $changed)
        if ($changed -gt 60000) { $opened = $true; Say "  the page changed -- Settings opened from y=$cand"; break }
    }
    Say "settings opened: $opened"
    if (-not $opened) { Say 'ABORT: could not open Settings with a verified click'; }

    if ($opened) {
        # --- 2. photograph it, then scroll it ---------------------------------------------------
        [void][W53D]::SetCursorPos(20, 20)
        Start-Sleep -Milliseconds 400
        $top = Shot $h 'settings_top'
        Say "settings top: $top"
        Say ("settings row bands: " + [W53D]::BrightBands($top, 40, 1250, 60, 780, 6, 5))

        # The wheel goes to the widget under the pointer, so the pointer has to be over the page.
        [void][W53D]::SetCursorPos($o.X + 400, $o.Y + 400)
        Start-Sleep -Milliseconds 250
        [W53D]::Wheel(-5)
        Start-Sleep -Milliseconds 700
        $mid = Shot $h 'settings_scrolled5'
        $d1 = (SafeDiff $top $mid 40 1250 60 780)
        Say "scroll -5 notches changed $d1 px"
        [W53D]::Wheel(-30)
        Start-Sleep -Milliseconds 900
        $bottom = Shot $h 'settings_bottom'
        $d2 = (SafeDiff $mid $bottom 40 1250 60 780)
        Say "scroll -30 more changed $d2 px (the bottom of the page, where the volume rows and Back are)"
        Say ("bottom row bands: " + [W53D]::BrightBands($bottom, 40, 1250, 60, 780, 6, 5))

        # --- 3. leave, which is the check a render cannot make ---------------------------------
        # ⛔ The Back row is found from PIXELS, not by probing rows downward with a real click:
        # every probe that lands on a setting row COMMITS a change (a toggle, a step), so a blind
        # sweep would scramble the very page it is photographing. The last bright band in a
        # fully scrolled page is Back - it is the last row the page builds.
        [void][W53D]::SetCursorPos(20, 20)
        Start-Sleep -Milliseconds 400
        $parked2 = Shot $h 'ref_parked_bottom'
        $bands = [W53D]::BrightBands($bottom, 40, 1250, 60, 780, 6, 5)
        Say "bottom bands for the Back lookup: $bands"
        $left = $false
        if ($bands) {
            $last = ($bands -split ';')[-1]
            $parts = $last -split '-'
            $by = [int]( ([int]$parts[0] + [int]$parts[1]) / 2 )
            Say "  last band is $last -> clicking Back at y=$by"
            if (Click-Verified $h $parked2 $by $o.X $o.Y 'back') {
                $post = Shot $h 'after_back'
                $delta = (SafeDiff $parked2 $post 40 1250 60 780)
                Say "  back press diff=$delta px"
                if ($delta -gt 60000) { $left = $true; Say '  the page changed after the Back press' }
            }
        }
        if (-not $left) {
            # Escape is the other real path out of this page, and it is the one a player reaches
            # for first. It is checked as a FALLBACK, so a working Back button is still what the
            # primary assertion describes.
            Say '  Back click did not leave the page; trying Escape'
            [void][W53D]::SetForegroundWindow($h)
            [void][W53D]::SetCursorPos(20, 20)
            Start-Sleep -Milliseconds 250
            $pre = Shot $h 'ref_parked_preesc'
            [void][W53D]::keybd_event(0x1B, 0, 0, [UIntPtr]::Zero)
            Start-Sleep -Milliseconds 120
            [void][W53D]::keybd_event(0x1B, 0, 2, [UIntPtr]::Zero)
            Start-Sleep -Milliseconds 1500
            $postEsc = Shot $h 'after_escape'
            $deltaEsc = (SafeDiff $pre $postEsc 40 1250 60 780)
            Say "  escape diff=$deltaEsc px"
            if ($deltaEsc -gt 60000) { $left = $true; Say '  Escape left the page' }
        }
        Say "left settings: $left"

        # --- 4. and play, so this run also proves the archive is playable ----------------------
        [void][W53D]::SetCursorPos(20, 20); Start-Sleep -Milliseconds 400
        $parked3 = Shot $h 'ref_parked_menu2'
        $started = $false
        foreach ($cand in @(181, 179, 183, 185, 176)) {
            if (-not (Click-Verified $h $parked3 $cand $o.X $o.Y "play")) { continue }
            $after = Shot $h "after_play_y$cand"
            $band = (SafeDiff $parked3 $after 40 1250 90 300)
            Say ("  play press y={0}: menu band diff={1} px" -f $cand, $band)
            if ($band -gt 150000) { $started = $true; Say '  the rows are gone -- the menu closed'; break }
        }
        Say "night started: $started"

        if ($started) {
            $t0 = Get-Date
            $elapsed = 0
            while ($elapsed -lt $NightSeconds) {
                Start-Sleep -Seconds 10
                $elapsed = [int]((Get-Date) - $t0).TotalSeconds
                $p.Refresh()
                if ($p.HasExited) { Say "process exited at ${elapsed}s code=$($p.ExitCode)"; break }
            }
            $final = Shot $h 'final'
            Say "final: $final (${elapsed}s of night)"
            if (Test-Path $parked3) { Say ("scene motion vs the front end: " + (SafeDiff $parked3 $final 0 1280 0 780) + " px") }
        }
    }

    $p.Refresh()
    Say "alive=$(-not $p.HasExited)"
}
finally {
    Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
}