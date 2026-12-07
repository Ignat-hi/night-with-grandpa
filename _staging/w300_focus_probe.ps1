# w300_focus_probe.ps1 -- why does synthetic input not reach the shipped exe?
#
# Measured 2026-11-23: a click at the measured Play row and a keybd_event Enter both left the
# menu pixel count unchanged (609 -> 613 -> 613). Unchanged is the tell: a click that landed on
# a row would have changed the page (Play leaves, Settings opens), so the input never arrived.
# That is a FOCUS problem, not a coordinate problem, and the two are distinguishable in one run.
#
# This probe reports, in order:
#   1. whether the game window is the foreground window at all
#   2. whether SetForegroundWindow + the AttachThreadInput dance makes it so
#   3. whether a PostMessage WM_KEYDOWN reaches the game's message loop (works without focus)
#   4. whether a real click works once focus is established
# Each step re-measures the menu pixel count, so "it worked" is a number, not an opinion.

$ErrorActionPreference = 'Continue'

Add-Type @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
public class W300F {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
  [DllImport("user32.dll")] public static extern bool SetFocus(IntPtr h);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,IntPtr e);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte scan,uint flags,IntPtr extra);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  public const uint LD=0x02, LU=0x04, KU=0x02;

  public static List<IntPtr> Find() {
    List<IntPtr> found = new List<IntPtr>();
    EnumWindows(delegate(IntPtr h, IntPtr l) {
      if (!IsWindowVisible(h)) return true;
      uint pid; GetWindowThreadProcessId(h, out pid);
      if (pid == 0) return true;
      try {
        string n = System.Diagnostics.Process.GetProcessById((int)pid).ProcessName;
        if (n.IndexOf("GrandpaNight", StringComparison.OrdinalIgnoreCase) >= 0 ||
            n.IndexOf("NightWithGrandpa", StringComparison.OrdinalIgnoreCase) >= 0) {
          RECT r; GetWindowRect(h, out r);
          if ((r.Right - r.Left) > 200 && (r.Bottom - r.Top) > 200) found.Add(h);
        }
      } catch { }
      return true;
    }, IntPtr.Zero);
    return found;
  }

  public static void Focus(IntPtr h) {
    ShowWindow(h, 9);              // SW_RESTORE
    BringWindowToTop(h);
    uint target; GetWindowThreadProcessId(h, out target);
    uint mine = GetCurrentThreadId();
    AttachThreadInput(mine, target, true);
    SetForegroundWindow(h);
    SetFocus(h);
    AttachThreadInput(mine, target, false);
  }

  public static void Key(IntPtr h, byte vk, bool post) {
    if (post) {
      PostMessage(h, 0x0100, (IntPtr)vk, (IntPtr)1);
      System.Threading.Thread.Sleep(60);
      PostMessage(h, 0x0101, (IntPtr)vk, (IntPtr)unchecked((long)0xC0000001));
    } else {
      keybd_event(vk, 0, 0, IntPtr.Zero);
      System.Threading.Thread.Sleep(60);
      keybd_event(vk, 0, KU, IntPtr.Zero);
    }
  }
}
"@
Add-Type -AssemblyName System.Drawing

function MenuPixels($r) {
    $mw = $r.Right - $r.Left; $mh = $r.Bottom - $r.Top
    $bmp = New-Object System.Drawing.Bitmap $mw, $mh
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($r.Left, $r.Top, 0, 0, (New-Object System.Drawing.Size $mw, $mh))
    $n = 0
    for ($y = [int]($mh * 0.08); $y -lt [int]($mh * 0.38); $y += 2) {
        for ($x = 0; $x -lt [int]($mw * 0.55); $x += 2) {
            $c = $bmp.GetPixel($x, $y)
            if ($c.R -gt 200 -and $c.G -gt 200 -and $c.B -gt 200) { $n++ }
        }
    }
    $g.Dispose(); $bmp.Dispose()
    return $n
}

$dir = 'E:\GNight\_ship\Beta1\Windows'
Get-Process GrandpaNight*,NightWithGrandpa* -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3
$p = Start-Process -FilePath (Join-Path $dir 'GrandpaNight.exe') -WorkingDirectory $dir -PassThru `
    -ArgumentList '-windowed','-resx=1280','-resy=720','-nosplash','-nosound'
Write-Output ("launched pid={0}" -f $p.Id)

$hwnd = [IntPtr]::Zero
$rect = New-Object W300F+RECT
$deadline = (Get-Date).AddSeconds(90)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 2
    $h = [W300F]::Find()
    if ($h.Count -gt 0) { $hwnd = $h[0]; [W300F]::GetWindowRect($hwnd, [ref]$rect) | Out-Null; break }
}
if ($hwnd -eq [IntPtr]::Zero) { throw "no window" }
Start-Sleep -Seconds 4
Write-Output ("hwnd={0} rect={1},{2} {3}x{4}" -f $hwnd, $rect.Left, $rect.Top, ($rect.Right-$rect.Left), ($rect.Bottom-$rect.Top))

$fg = [W300F]::GetForegroundWindow()
Write-Output ("foreground before focus: {0}  (game? {1})" -f $fg, ($fg -eq $hwnd))
Write-Output ("menu pixels baseline: {0}" -f (MenuPixels $rect))

[W300F]::Focus($hwnd)
Start-Sleep -Milliseconds 700
$fg2 = [W300F]::GetForegroundWindow()
Write-Output ("foreground after focus:  {0}  (game? {1})" -f $fg2, ($fg2 -eq $hwnd))

# 3. message-level Enter, which does not need focus
[W300F]::Key($hwnd, 0x0D, $true)
Start-Sleep -Seconds 3
$afterPost = MenuPixels $rect
Write-Output ("menu pixels after PostMessage Enter: {0}" -f $afterPost)

if ($afterPost -gt 300) {
    # 4. real click at the measured Play row
    $w = $rect.Right - $rect.Left; $hh = $rect.Bottom - $rect.Top
    [W300F]::SetCursorPos([int]($rect.Left + 0.25 * $w), [int]($rect.Top + 0.070 * $hh)) | Out-Null
    Start-Sleep -Milliseconds 300
    [W300F]::mouse_event([W300F]::LD, 0, 0, 0, [IntPtr]::Zero)
    Start-Sleep -Milliseconds 90
    [W300F]::mouse_event([W300F]::LU, 0, 0, 0, [IntPtr]::Zero)
    Start-Sleep -Seconds 3
    Write-Output ("menu pixels after click: {0}" -f (MenuPixels $rect))
}

# 5. keybd_event Enter with focus established
[W300F]::Key($hwnd, 0x0D, $false)
Start-Sleep -Seconds 3
Write-Output ("menu pixels after keybd_event Enter: {0}" -f (MenuPixels $rect))

Get-Process GrandpaNight*,NightWithGrandpa* -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Output "probe done."
