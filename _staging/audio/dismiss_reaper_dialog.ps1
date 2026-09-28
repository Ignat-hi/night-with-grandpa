param(
    [int]$ButtonId = 6,          # 6 = "No" (discard), 2 = "Save", 1 = "OK/Yes"
    [string]$Title = "REAPER Query"
)

Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
using System.Collections.Generic;
public class Dn {
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr h, EnumProc cb, IntPtr l);
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowTextW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassNameW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr SendMessageW(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetDlgCtrlID(IntPtr h);
  public static IntPtr Find(uint t, string cls, string title) {
    IntPtr f = IntPtr.Zero;
    EnumWindows((h,l)=>{ uint p; GetWindowThreadProcessId(h,out p);
      var c = new StringBuilder(256); GetClassNameW(h,c,256);
      var s = new StringBuilder(512); GetWindowTextW(h,s,512);
      if (p==t && c.ToString()==cls && s.ToString()==title && IsWindowVisible(h)) { f=h; return false; }
      return true; }, IntPtr.Zero);
    return f;
  }
  public static IntPtr Child(IntPtr parent, int id) {
    IntPtr f = IntPtr.Zero;
    EnumChildWindows(parent,(h,l)=>{ if (GetDlgCtrlID(h)==id && f==IntPtr.Zero) { f=h; return false; } return true; }, IntPtr.Zero);
    return f;
  }
  public static string Text(IntPtr parent) {
    string r = "";
    EnumChildWindows(parent,(h,l)=>{ var t=new StringBuilder(1024); GetWindowTextW(h,t,1024);
      if (t.Length>0) r += t.ToString() + " | "; return true; }, IntPtr.Zero);
    return r;
  }
}
"@

$proc = Get-Process reaper -ErrorAction SilentlyContinue
if (-not $proc) { Write-Output "REAPER not running"; exit 1 }
$dlg = [Dn]::Find([uint32]$proc.Id, "#32770", $Title)
if ($dlg -eq [IntPtr]::Zero) { Write-Output "no '$Title' dialog present"; exit 0 }

Write-Output "dialog text: $([Dn]::Text($dlg))"
$btn = [Dn]::Child($dlg, $ButtonId)
if ($btn -eq [IntPtr]::Zero) { Write-Output "button id $ButtonId not found"; exit 1 }
[void][Dn]::SetForegroundWindow($dlg)
Start-Sleep -Milliseconds 250
[void][Dn]::SendMessageW($btn, 0x00F5, [IntPtr]::Zero, [IntPtr]::Zero)   # BM_CLICK
Start-Sleep -Milliseconds 1200
$still = [Dn]::Find([uint32]$proc.Id, "#32770", $Title)
Write-Output "clicked button id $ButtonId; dialog still present: $($still -ne [IntPtr]::Zero)"
