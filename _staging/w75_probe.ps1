# w75_probe.ps1 -- minimal packaged-game input probe.
#
# WHY.  The "no gameplay / cannot enter the park" complaint needs a walk test in the
# real packaged process, not a theory.  windows-mcp can move the mouse and click, but it
# cannot HOLD a key (its Shortcut presses and releases), and a tap moves the character a
# few centimetres.  So this script does the one thing the MCP layer cannot: a real
# key-down / sleep / key-up, plus a PrintWindow capture that photographs the window's own
# pixels (a browser on top cannot produce a wrong frame).
#
# Every input goes through SendInput-style keybd_event on the FOREGROUND window, and the
# window is switched to the foreground first -- an unfocused UE window receives no keys.
#
# Usage:
#   .\w75_probe.ps1 -Focus
#   .\w75_probe.ps1 -Tap 0xC0                 # console key
#   .\w75_probe.ps1 -Hold 0x57 -Seconds 8     # hold W
#   .\w75_probe.ps1 -Shot _staging\w75_x.png

param(
    [switch]$Focus,
    [string]$Tap = '',
    [string]$Hold = '',
    [int]$Seconds = 5,
    [string]$Shot = '',
    [string]$Title = 'Nightwithgrandpa'
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

if (-not ('W75P' -as [type])) {
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @'
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

public class W75P {
    [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, IntPtr dwExtraInfo);
    [DllImport("user32.dll")] public static extern IntPtr FindWindow(string cls, string name);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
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

    public static bool Focus(IntPtr h) {
        if (h == IntPtr.Zero) return false;
        if (IsIconic(h)) ShowWindow(h, 9);
        SetForegroundWindow(h);
        System.Threading.Thread.Sleep(400);
        return GetForegroundWindow() == h;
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

$h = [W75P]::Find($Title)
if ($h -eq [IntPtr]::Zero) { Write-Output 'WINDOW_NOT_FOUND'; exit 2 }
Write-Output ("window=0x{0:X}" -f [int64]$h)

if ($Focus) {
    $ok = [W75P]::Focus($h)
    Write-Output ("focused={0} foreground=0x{1:X}" -f $ok, [int64][W75P]::GetForegroundWindow())
}

if ($Tap -ne '') {
    [W75P]::Focus($h) | Out-Null
    [W75P]::Tap([Convert]::ToByte($Tap, 16))
    Write-Output ("tapped=0x{0}" -f $Tap)
}

if ($Hold -ne '') {
    [W75P]::Focus($h) | Out-Null
    $vk = [Convert]::ToByte($Hold, 16)
    [W75P]::Down($vk)
    Write-Output ("holding=0x{0} for {1}s" -f $Hold, $Seconds)
    Start-Sleep -Seconds $Seconds
    [W75P]::Up($vk)
    Write-Output 'released'
}

if ($Shot -ne '') {
    $full = [System.IO.Path]::GetFullPath($Shot)
    $r = [W75P]::Capture($h, $full)
    Write-Output ("shot={0}" -f $r)
}
