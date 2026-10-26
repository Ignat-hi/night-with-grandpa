# w45_beta_probe.ps1 -- verify the FIXED packaged build: the front end must LEAVE, and the night must RUN.
#
# The failure this is written against was not a refusal, it was a teardown: CloseMenu() unpaused the
# world and the front end stayed drawn over it (beta0_receipt 6.4). So every gate here is about the
# front end actually leaving and about the SIMULATION being alive after it does:
#
#   1. wake (a frozen window repaints only after a click) and require the front end to be DRAWN,
#   2. require the app to be REPAINTING (two consecutive captures differ),
#   3. hover PLAY and require the row to brighten (slab 64 -> hovered 90), so the click lands,
#   4. click, then require the title glyphs to LEAVE within 20 s -> FRONT_END_CLOSED_AT,
#   5. hold W and require the view to move -> the night is running and input is game-only,
#   6. press Escape, require the front end to COME BACK (the pause page), then click its first row
#      and require it to leave again -> hide/show/hide is one round trip,
#   7. run the night and require the scene to keep changing -> the clock is ticking.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'betafix',
    [int]$NightSeconds = 380,
    [int]$WakeTimeoutSeconds = 120,
    [switch]$SkipPauseTest,
    [switch]$Torch,
    # Extra command-line switches for the app, so the same gate can drive a
    # Development archive with -abslog and recover the [GNLog] lines the
    # Shipping build compiles out. Pass -abslog=<path>, NOT -log: a console
    # window steals the foreground the click gate depends on.
    [string[]]$ExtraArgs = @(),
    # Named so it survives powershell.exe -File argument parsing: a bare
    # "-ExtraArgs -abslog=..." is ambiguous (the value starts with a dash),
    # and -File rejects it. Give this the file to write the engine log to.
    [string]$AbsLog = ''
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Text;
public class FB {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
    [DllImport("user32.dll")] public static extern IntPtr SetFocus(IntPtr h);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref POINT p);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr pid);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, IntPtr extra);
    [DllImport("user32.dll", SetLastError = true)] public static extern uint SendInput(uint n, INPUT[] inputs, int size);

    public delegate bool EnumProc(IntPtr h, IntPtr l);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
    [StructLayout(LayoutKind.Sequential)] public struct MOUSEINPUT { public int dx, dy; public uint mouseData, dwFlags, time; public IntPtr dwExtraInfo; }
    [StructLayout(LayoutKind.Sequential)] public struct INPUT { public uint type; public MOUSEINPUT mi; }

    public static long FindWindowByPid(uint pid) {
        long found = 0;
        EnumWindows(delegate(IntPtr h, IntPtr l) {
            uint p;
            GetWindowThreadProcessId(h, out p);
            if (p == pid && IsWindowVisible(h)) {
                StringBuilder sb = new StringBuilder(256);
                GetClassName(h, sb, 256);
                if (sb.ToString() == "UnrealWindow") { found = h.ToInt64(); return false; }
            }
            return true;
        }, IntPtr.Zero);
        return found;
    }
    public static bool ForceForeground(IntPtr h) {
        keybd_event(0x12, 0, 0, IntPtr.Zero);
        keybd_event(0x12, 0, 2, IntPtr.Zero);
        IntPtr fg = GetForegroundWindow();
        uint fgTid = GetWindowThreadProcessId(fg, IntPtr.Zero);
        uint gameTid = GetWindowThreadProcessId(h, IntPtr.Zero);
        uint myTid = GetCurrentThreadId();
        AttachThreadInput(myTid, fgTid, true);
        AttachThreadInput(myTid, gameTid, true);
        bool ok = SetForegroundWindow(h);
        BringWindowToTop(h);
        SetFocus(h);
        AttachThreadInput(myTid, gameTid, false);
        AttachThreadInput(myTid, fgTid, false);
        return ok;
    }
    public static void MoveTo(int sx, int sy) {
        INPUT[] a = new INPUT[1];
        a[0].type = 0;
        a[0].mi.dx = (int)(sx * 65535.0 / (GetSystemMetrics(78) - 1));
        a[0].mi.dy = (int)(sy * 65535.0 / (GetSystemMetrics(79) - 1));
        a[0].mi.dwFlags = 0x0001 | 0x8000 | 0x4000;
        SendInput(1, a, Marshal.SizeOf(typeof(INPUT)));
    }
    public static void Down() { INPUT[] a = new INPUT[1]; a[0].type = 0; a[0].mi.dwFlags = 0x0002; SendInput(1, a, Marshal.SizeOf(typeof(INPUT))); }
    public static void Up()   { INPUT[] a = new INPUT[1]; a[0].type = 0; a[0].mi.dwFlags = 0x0004; SendInput(1, a, Marshal.SizeOf(typeof(INPUT))); }
    public static void Key(byte vk, bool down) { keybd_event(vk, 0, down ? (uint)0 : (uint)2, IntPtr.Zero); }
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
    public static string Bands(string path, int x, int y0, int y1, int bgY) {
        using (Bitmap b = new Bitmap(path)) {
            int bg = (int)(0.299 * b.GetPixel(x, bgY).R + 0.587 * b.GetPixel(x, bgY).G + 0.114 * b.GetPixel(x, bgY).B);
            StringBuilder sb = new StringBuilder();
            int start = -1;
            for (int y = y0; y <= y1; y++) {
                Color c = b.GetPixel(x, y);
                int l = (int)(0.299 * c.R + 0.587 * c.G + 0.114 * c.B);
                if (l > bg + 6 && start < 0) start = y;
                if (l <= bg + 6 && start >= 0) { sb.Append(start + "-" + (y - 1) + ";"); start = -1; }
            }
            if (start >= 0) sb.Append(start + "-" + y1 + ";");
            return "bg=" + bg + " bands=" + sb.ToString();
        }
    }
    public static string Lum(string path, int x, int y0, int y1) {
        using (Bitmap b = new Bitmap(path)) {
            double s = 0; int n = 0;
            for (int y = y0; y <= y1 && y < b.Height; y++) { Color c = b.GetPixel(x, y); s += 0.299 * c.R + 0.587 * c.G + 0.114 * c.B; n++; }
            return (n == 0 ? "n/a" : (s / n).ToString("F1"));
        }
    }
    public static long TextPixels(string path, int x0, int x1, int y0, int y1, int thr) {
        using (Bitmap b = new Bitmap(path)) {
            long n = 0;
            for (int y = y0; y < y1 && y < b.Height; y++)
                for (int x = x0; x < x1 && x < b.Width; x++) {
                    Color c = b.GetPixel(x, y);
                    if (0.299 * c.R + 0.587 * c.G + 0.114 * c.B > thr) n++;
                }
            return n;
        }
    }
    public static double Mean(string path) {
        using (Bitmap b = new Bitmap(path)) {
            double s = 0; long n = 0;
            for (int y = 31; y < b.Height; y += 2)
                for (int x = 0; x < b.Width; x += 2) {
                    Color c = b.GetPixel(x, y);
                    s += 0.299 * c.R + 0.587 * c.G + 0.114 * c.B; n++;
                }
            return n == 0 ? 0 : s / n;
        }
    }
    public static long Diff(string a, string b) {
        using (Bitmap x = new Bitmap(a))
        using (Bitmap y = new Bitmap(b)) {
            if (x.Width != y.Width || x.Height != y.Height) return -1;
            long n = 0;
            for (int j = 0; j < y.Height; j += 2)
                for (int i = 0; i < x.Width; i += 2)
                    if (x.GetPixel(i, j).ToArgb() != y.GetPixel(i, j).ToArgb()) n++;
            return n;
        }
    }
}
"@

$shotDir = "E:\GNight\_staging\w45_$Tag"
New-Item -ItemType Directory -Force -Path $shotDir | Out-Null
Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
Start-Sleep -Seconds 2

$launchArgs = @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash')
$launchArgs += $ExtraArgs
if ($AbsLog -ne '') { $launchArgs += ("-abslog=" + $AbsLog) }
$p = Start-Process -FilePath $Exe -ArgumentList $launchArgs -PassThru
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    if ($p.HasExited) { Write-Output '## EXITED_EARLY'; exit 1 }
    $w = [FB]::FindWindowByPid([uint32]$p.Id)
    if ($w -ne 0) { $h = [IntPtr]$w; break }
}
if ($h -eq [IntPtr]::Zero) { Write-Output '## NO_WINDOW'; exit 1 }
Write-Output "## window=$($h.ToInt64()) found_after=${i}s pid=$($p.Id)"
Start-Sleep -Seconds 6
[void][FB]::ForceForeground($h)
Write-Output "## foreground_is_game=$([FB]::GetForegroundWindow() -eq $h)"

# THE FOREGROUND IS CONTESTED ON THIS DESKTOP AND THAT IS WHAT MAKES A CLICK FLAKY.
# Measured: `after_force foreground_is_game=False foreground=0x30432 'RustDesk'` - a remote-desktop
# agent can hold the foreground when the game starts and can take it back later. A button press on a
# window that is not foreground is spent on the activation, and NOTHING in the click path is missing:
# the pointer still hovers the row (64 -> 90) because WM_MOUSEMOVE goes to the window under the
# cursor regardless of activation. So every press below waits for the foreground to actually be the
# game, re-asserting until it is, and prints the state it got.
$fgOk = $false
for ($k = 0; $k -lt 30; $k++) {
    if ([FB]::GetForegroundWindow() -eq $h) { $fgOk = $true; break }
    [void][FB]::ForceForeground($h)
    Start-Sleep -Milliseconds 300
}
Write-Output "## foreground_before_wake=$fgOk"

# ---- 1: wake. Bottom-left of the client cannot be a menu row.
$wake = New-Object FB+POINT; $wake.X = 30; $wake.Y = 690
[void][FB]::ClientToScreen($h, [ref]$wake)
[void][FB]::SetCursorPos($wake.X, $wake.Y)
Start-Sleep -Milliseconds 300
Write-Output "## wake_click at client(30,690)"
[FB]::MoveTo($wake.X, $wake.Y); Start-Sleep -Milliseconds 200
[FB]::Down(); Start-Sleep -Milliseconds 90; [FB]::Up()

# ---- 2: drawn AND repainting.
$awake = $false; $prev = $null
for ($t = 0; $t -le $WakeTimeoutSeconds; $t += 2) {
    Start-Sleep -Seconds 2
    $p.Refresh()
    if ($p.HasExited) { Write-Output '## EXITED_WHILE_WAKING'; exit 1 }
    $f = Join-Path $shotDir (('k{0:d3}.png' -f $t))
    if (-not [FB]::Capture($h, $f)) { continue }
    $txt = [FB]::TextPixels($f, 40, 340, 55, 130, 180)
    $chg = 'n/a'
    if ($null -ne $prev) { $chg = [FB]::Diff($prev, $f) }
    $prev = $f
    Write-Output "## wake t=${t}s title_text_px=$txt px_changed_vs_prev=$chg"
    if ($txt -gt 1000) { $awake = $true; if ($chg -ne 'n/a' -and [long]$chg -gt 500) { break } }
}
if (-not $awake) { Write-Output '## FRONT_END_NEVER_DREW'; Stop-Process -Id $p.Id -Force; exit 1 }

# ---- 3: rows from the live frame, hover PLAY.
$live = Join-Path $shotDir 'live.png'
[void][FB]::Capture($h, $live)
$bandText = [FB]::Bands($live, 200, 100, 320, 340)
Write-Output "## image $bandText"
$m = [regex]::Matches($bandText, '(\d+)-(\d+);')
$rows = @()
foreach ($b in $m) {
    $y0 = [int]$b.Groups[1].Value; $y1 = [int]$b.Groups[2].Value
    if ((($y1 - $y0) -ge 20) -and (($y1 - $y0) -le 60)) { $rows += ,@(($y0 - 31), ($y1 - 31)) }
}
if ($rows.Count -gt 3) { $rows = $rows[($rows.Count - 3)..($rows.Count - 1)] }
Write-Output "## rows_client=$($rows.Count)"
for ($j = 0; $j -lt $rows.Count; $j++) { Write-Output "##   row[$j] client $($rows[$j][0])..$($rows[$j][1])" }
if ($rows.Count -lt 3) { Write-Output '## FEWER_THAN_THREE_ROWS'; Stop-Process -Id $p.Id -Force; exit 1 }

# Lum() formats with the machine's decimal separator, so on this ru-RU box an idle row reads as
# the STRING "64,1". A bare [double] cast of that string parses as 641 - the comma reads as a
# thousands separator - so the hover guard written as `if ([double]$hp -lt 66.0)` never fired.
# Measured on this box (_staging/w45_casttest.ps1): [double]"64,1" -> 641, lt66=False. The gate
# therefore clicked a row its own instrument had logged as IDLE (64), the press went nowhere, and
# the run ended by accusing the product of a dead menu. Parse explicitly, invariant, comma decimal.
function ConvertTo-Lum([string]$s) {
    $v = 0.0
    $t = $s.Replace(',', '.')
    if ([double]::TryParse($t, [System.Globalization.NumberStyles]::Float, [System.Globalization.CultureInfo]::InvariantCulture, [ref]$v)) { return $v }
    return -1.0
}

$cx = 400
$cy = [int](($rows[0][0] + $rows[0][1]) / 2)
$pt = New-Object FB+POINT; $pt.X = $cx; $pt.Y = $cy
[void][FB]::ClientToScreen($h, [ref]$pt)

# ---- 4: press PLAY only on a measured hover, and retry. A press that Slate declines is a real
# product behaviour (receipt 6.8.1) whose documented workaround is "click it again", so the gate
# does what the player is told to do: up to three attempts, each gated on a measured hover.
$closedAt = -1
for ($attempt = 1; $attempt -le 3 -and $closedAt -lt 0; $attempt++) {
    [FB]::MoveTo($pt.X, $pt.Y)
    Start-Sleep -Milliseconds 1500
    $hov = Join-Path $shotDir ("hover_a{0}.png" -f $attempt)
    [void][FB]::Capture($h, $hov)
    $hp = [FB]::Lum($hov, 400, $rows[0][0] + 31 + 4, $rows[0][1] + 31 - 4)
    $hv = ConvertTo-Lum $hp
    Write-Output "## attempt ${attempt} hover Play=$hp (parsed $hv; 64 slab / 90 hovered / 44 pressed)"
    if ($hv -lt 66.0) { Write-Output "## NOT_HOVERED attempt ${attempt} (refusing to click blind)"; continue }

    $fgPlay = $false
    for ($k = 0; $k -lt 30; $k++) {
        if ([FB]::GetForegroundWindow() -eq $h) { $fgPlay = $true; break }
        [void][FB]::ForceForeground($h)
        Start-Sleep -Milliseconds 300
    }
    Write-Output "## foreground_before_play_press=$fgPlay"
    Write-Output "## CLICK Play at client=($cx,$cy) screen=($($pt.X),$($pt.Y)) foreground=$([FB]::GetForegroundWindow() -eq $h)"
    [FB]::Down(); Start-Sleep -Milliseconds 140; [FB]::Up()

    for ($t = 0; $t -le 10; $t += 2) {
        Start-Sleep -Seconds 2
        $p.Refresh()
        if ($p.HasExited) { Write-Output "## APP_EXITED t=${t}s"; break }
        $f = Join-Path $shotDir (('c{0:d3}_a{1}.png' -f $t, $attempt))
        [void][FB]::Capture($h, $f)
        $txt = [FB]::TextPixels($f, 40, 340, 55, 130, 180)
        Write-Output "## after_click t=${t}s attempt=$attempt title_text_px=$txt"
        if ($txt -lt 300) { $closedAt = $t; Write-Output "## FRONT_END_CLOSED_AT=${t}s attempt=$attempt"; break }
    }
}
if ($closedAt -lt 0) { Write-Output '## FRONT_END_STILL_DRAWN (three presses, each gated on a measured hover)'; $p.Refresh(); if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }; exit 1 }

# ---- 4b (optional): the torch. The flashlight starts at intensity 0 (GNCharacter.cpp:58, F maps to
# FlashlightAction at :240), so this is the lit/unlit pair at the SAME pose, 2 s apart.
#
# Do not read these two means as an exposure test. A whole-frame mean says where the camera points, not
# how the scene is lit: on this archive the spawn pose measures ~28.6 and a pose turned up into the
# canopy measures 4.32 for a whole 360 s night (beta0_receipt 6.6 item 10). The pair below is useful
# because the pose is held fixed, and even then the mean only moves ~6% - see the note at the verdict.
if ($Torch) {
    Start-Sleep -Seconds 2
    $off = Join-Path $shotDir 'torch_off.png'
    [void][FB]::Capture($h, $off)
    $mOff = [FB]::Mean($off)
    [FB]::Key(0x46, $true); Start-Sleep -Milliseconds 80; [FB]::Key(0x46, $false)
    Start-Sleep -Seconds 2
    $on = Join-Path $shotDir 'torch_on.png'
    [void][FB]::Capture($h, $on)
    $mOn = [FB]::Mean($on)
    Write-Output "## torch off_mean=$([math]::Round($mOff,2)) on_mean=$([math]::Round($mOn,2)) px_changed=$([FB]::Diff($off, $on))"
    # NO VERDICT FROM THE MEAN. A torch is a cone covering a few percent of a 1280x720 frame, so its
    # contribution to a whole-frame mean is capped by that percentage however bright it is: this line
    # printed TORCH_NO_MEASURABLE_EFFECT (+6%) on 2026-10-25 for a run where the lit band on the tree
    # trunk is plainly visible (3.39x locally, 1.00x on the sky and ground controls). The local
    # instrument is _staging\w45_torch_band.py, which compares a lit region against controls the light
    # cannot reach. Report the two means as data and let that decide.
    Write-Output "## torch mean_off=$mOff mean_on=$mOn - a MEAN CANNOT SEE A CONE; measure local bands (w45_torch_band.py)"
}

# ---- 5: the SIMULATION is alive. W must move the player.
Start-Sleep -Seconds 3
$wA = Join-Path $shotDir 'walkA.png'
[void][FB]::Capture($h, $wA)
[FB]::Key(0x57, $true)
Start-Sleep -Milliseconds 2500
[FB]::Key(0x57, $false)
Start-Sleep -Milliseconds 700
$wB = Join-Path $shotDir 'walkB.png'
[void][FB]::Capture($h, $wB)
$dMove = [FB]::Diff($wA, $wB)
Write-Output "## after_W px_changed=$dMove title_text_px=$([FB]::TextPixels($wB, 40, 340, 55, 130, 180))"
if ($dMove -gt 3000) { Write-Output '## NIGHT_RUNNING (input moved the view)' } else { Write-Output '## NIGHT_FROZEN (W changed nothing)' }

# ---- 6: Esc must bring the SAME widget back (pause page), and its first row must dismiss it.
if (-not $SkipPauseTest) {
    [FB]::Key(0x1B, $true); Start-Sleep -Milliseconds 80; [FB]::Key(0x1B, $false)
    Start-Sleep -Seconds 3
    $e1 = Join-Path $shotDir 'esc1.png'
    [void][FB]::Capture($h, $e1)
    $t1 = [FB]::TextPixels($e1, 40, 340, 55, 130, 180)
    $bands1 = [FB]::Bands($e1, 200, 100, 320, 340)
    Write-Output "## after_esc title_text_px=$t1 image $bands1"

    if ($t1 -gt 300) {
        Write-Output '## PAUSE_MENU_BACK (the widget was hidden, not destroyed)'
        # The first row of the pause page is Resume, and its rect is the SAME rect measured on the
        # front end before PLAY ($rows[0], client 135..164): both pages are one widget with one row
        # geometry, and the two captures say so - the front end's row 0 (Play) sits at client 135..164, the pause page's row 0 (Resume) at
        # 133..161 (_staging/w45_betafix6/esc1.png, 2026-10-26).
        #
        # The previous detector kept only slab bands 20..60 px tall. On the pause page rows 2 and 3
        # merge into ONE 82 px band (bands `100-119;145-227;235-265`), so the single band it kept was
        # the THIRD row, the abandon-night row. That click returns to the front end, and the gate reported
        # `PAUSE_ROUNDTRIP_FAILED` for a resume it never attempted
        # (_staging/w46_betafix6_out.txt:21-25; n000.png is the front end with its third row hovered).
        # Anchor on the measured rect, then prove a label is drawn there before any click.
        $pr0 = @($rows[0][0], $rows[0][1])
        $pr0txt = [FB]::TextPixels($e1, 40, 340, $pr0[0] + 31, $pr0[1] + 31, 180)
        Write-Output "## pause_row0 client=$($pr0[0])..$($pr0[1]) label_text_px=$pr0txt"
        if ($pr0txt -lt 200) {
            Write-Output '## PAUSE_ROW0_NOT_FOUND (no label in the measured row band; refusing to click blind)'
        } else {
            $rt = New-Object FB+POINT
            $rt.X = $cx
            $rt.Y = [int](($pr0[0] + $pr0[1]) / 2)
            [void][FB]::ClientToScreen($h, [ref]$rt)
            for ($k = 0; $k -lt 30; $k++) {
                if ([FB]::GetForegroundWindow() -eq $h) { break }
                [void][FB]::ForceForeground($h)
                Start-Sleep -Milliseconds 300
            }
            Write-Output "## foreground_before_resume_press=$([FB]::GetForegroundWindow() -eq $h)"
            [FB]::MoveTo($rt.X, $rt.Y)
            Start-Sleep -Milliseconds 1200
            $rh = Join-Path $shotDir 'resume_hover.png'
            [void][FB]::Capture($h, $rh)
            $rhp = [FB]::Lum($rh, 400, $pr0[0] + 31 + 4, $pr0[1] + 31 - 4)
            Write-Output "## resume_row_hover_lum=$rhp target_client=($($rt.X),$($rt.Y)) parsed=$(ConvertTo-Lum $rhp)"
            if ((ConvertTo-Lum $rhp) -lt 66.0) {
                Write-Output '## RESUME_NOT_HOVERED (refusing to click blind)'
            } else {
                [FB]::Down(); Start-Sleep -Milliseconds 140; [FB]::Up()
                Start-Sleep -Seconds 3
                $e2 = Join-Path $shotDir 'esc2.png'
                [void][FB]::Capture($h, $e2)
                $t2 = [FB]::TextPixels($e2, 40, 340, 55, 130, 180)
                # `title_text_px` ALONE CANNOT SEPARATE THE TWO STATES, and that is how the old
                # verdict passed a screen that had thrown the night away: the pause page and the
                # front end both draw the game title across image y 55..130 (2064 px vs 2055 px), so
                # "title still drawn" was true in both. The discriminator is the WORLD, by input:
                # only a possessed pawn in a live night answers W. Printed both ways round so a
                # future reader can see which way the numbers went.
                $dResume = [FB]::Diff($e2, $wB)
                [FB]::Key(0x57, $true); Start-Sleep -Milliseconds 1200; [FB]::Key(0x57, $false)
                Start-Sleep -Milliseconds 700
                $wC = Join-Path $shotDir 'walkC.png'
                [void][FB]::Capture($h, $wC)
                $dAfter = [FB]::Diff($wC, $e2)
                Write-Output "## after_resume_click title_text_px=$t2 vs_night_px=$dResume input_moved_px=$dAfter"
                if (($t2 -lt 300) -and ($dAfter -gt 3000)) {
                    Write-Output '## PAUSE_ROUNDTRIP_OK (pause page drawn, Resume dismissed it, the world took input)'
                } else {
                    Write-Output '## PAUSE_ROUNDTRIP_FAILED (need title_text_px<300 and input_moved_px>3000)'
                }
            }
        }
    } else {
        Write-Output '## PAUSE_MENU_NOT_SHOWN (Esc did not re-present the front end)'
    }
}

# ---- 7: the night itself. A running night keeps changing.
$prevNight = $null
for ($s = 0; $s -lt $NightSeconds; $s += 20) {
    Start-Sleep -Seconds 20
    $p.Refresh()
    if ($p.HasExited) { Write-Output "## APP_EXITED_DURING_NIGHT t=${s}s exit_code=$($p.ExitCode)"; break }
    $f = Join-Path $shotDir (('n{0:d3}.png' -f $s))
    [void][FB]::Capture($h, $f)
    $txt = [FB]::TextPixels($f, 40, 340, 55, 130, 180)
    $sub = [FB]::TextPixels($f, 200, 1080, 600, 700, 200)
    $chg = 'n/a'
    if ($null -ne $prevNight) { $chg = [FB]::Diff($prevNight, $f) }
    $prevNight = $f
    Write-Output "## night t=${s}s title_text_px=$txt subtitle_band_text_px=$sub px_changed_vs_prev=$chg mean=$([math]::Round([FB]::Mean($f),2))"
}

$p.Refresh()
Write-Output "## alive=$(-not $p.HasExited) dir=$shotDir"
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Write-Output '## done'
