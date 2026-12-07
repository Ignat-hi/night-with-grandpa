# w78_type.ps1 -- type a STRING into the focused game window, then press Enter.
#
# WHY. The console command `DisplayAll GNCharacter` makes the engine dump every live
# GNCharacter's properties -- including its location and rotation -- into the log. That is
# the only way to learn where the packaged pawn actually IS, because the game logs
# `player=(...)` only on chase beats, and at 11 s the threat had already caught it.
#
# SendInput with KEYEVENTF_UNICODE types characters regardless of keyboard layout, which a
# VK-per-character approach cannot do for arbitrary text.
#
# Usage:
#   .\w78_type.ps1 -Text "DisplayAll GNCharacter"
#   .\w78_type.ps1 -Text "DisplayAll GNCharacter" -NoEnter
param(
    [string]$Text = '',
    [switch]$NoEnter,
    [string]$Title = 'NightWithGrandpa'
)

$ErrorActionPreference = 'Stop'

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Text;

public class W78T {
    [StructLayout(LayoutKind.Sequential)] public struct KEYBDINPUT {
        public ushort wVk; public ushort wScan; public uint dwFlags; public uint time;
        public IntPtr dwExtraInfo;
    }
    [StructLayout(LayoutKind.Explicit)] public struct INPUT {
        [FieldOffset(0)] public uint type;
        [FieldOffset(8)] public KEYBDINPUT ki;
    }
    [DllImport("user32.dll")] public static extern uint SendInput(uint n, INPUT[] p, int cb);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, IntPtr l);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern int GetWindowTextLength(IntPtr h);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    public delegate bool EnumWindowsProc(IntPtr h, IntPtr l);

    public static IntPtr Find(string match) {
        IntPtr best = IntPtr.Zero; int bestArea = 0;
        EnumWindows(delegate(IntPtr h, IntPtr l) {
            if (!IsWindowVisible(h)) return true;
            int n = GetWindowTextLength(h);
            if (n <= 0) return true;
            StringBuilder sb = new StringBuilder(n + 2);
            GetWindowText(h, sb, sb.Capacity);
            if (sb.ToString().IndexOf(match, StringComparison.OrdinalIgnoreCase) < 0) return true;
            RECT r; if (!GetWindowRect(h, out r)) return true;
            int area = (r.Right - r.Left) * (r.Bottom - r.Top);
            if (area > bestArea) { bestArea = area; best = h; }
            return true;
        }, IntPtr.Zero);
        return best;
    }

    public static void Char(char c) {
        INPUT[] a = new INPUT[2];
        a[0].type = 1; a[0].ki.wScan = (ushort)c; a[0].ki.dwFlags = 0x0004;   // KEYEVENTF_UNICODE
        a[1].type = 1; a[1].ki.wScan = (ushort)c; a[1].ki.dwFlags = 0x0004 | 0x0002;
        SendInput(2, a, Marshal.SizeOf(typeof(INPUT)));
        System.Threading.Thread.Sleep(18);
    }

    public static void Enter() {
        INPUT[] a = new INPUT[2];
        a[0].type = 1; a[0].ki.wVk = 0x0D; a[0].ki.dwFlags = 0;
        a[1].type = 1; a[1].ki.wVk = 0x0D; a[1].ki.dwFlags = 0x0002;
        SendInput(2, a, Marshal.SizeOf(typeof(INPUT)));
    }
}
"@

$h = [W78T]::Find($Title)
if ($h -eq [IntPtr]::Zero) { Write-Output "NO WINDOW matching $Title"; exit 2 }
[W78T]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 350
Write-Output ("window=0x{0:X}  typing {1} chars" -f [int64]$h, $Text.Length)
foreach ($c in $Text.ToCharArray()) { [W78T]::Char($c) }
Start-Sleep -Milliseconds 250
if (-not $NoEnter) { [W78T]::Enter() }
Write-Output "typed"
exit 0
