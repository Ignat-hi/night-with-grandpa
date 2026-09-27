# focus_pie.ps1 — force OS focus onto the PIE viewport window, then sample velocity.
$ErrorActionPreference = 'Continue'

Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public class Win {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern int GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowTextW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassNameW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern IntPtr SetActiveWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool attach);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();

  public static IntPtr Find(uint want, string titleContains) {
    IntPtr found = IntPtr.Zero;
    EnumWindows((h,l) => {
      uint pid; GetWindowThreadProcessId(h, out pid);
      if (pid == want && IsWindowVisible(h)) {
        var t = new StringBuilder(512); GetWindowTextW(h,t,512);
        if (t.Length > 0) { if (titleContains == null || t.ToString().Contains(titleContains)) { found = h; return false; } }
      }
      return true; }, IntPtr.Zero);
    return found;
  }
  public static bool ForceForeground(IntPtr h) {
    uint fgThread = GetCurrentThreadId();
    uint targetThread = (uint)GetWindowThreadProcessId(h, out _);
    AttachThreadInput(targetThread, fgThread, true);
    ShowWindow(h, 9);            // SW_RESTORE
    BringWindowToTop(h);
    bool ok = SetForegroundWindow(h);
    SetActiveWindow(h);
    AttachThreadInput(targetThread, fgThread, false);
    return ok;
  }
  public static string Fg() {
    IntPtr h = GetForegroundWindow(); uint pid; GetWindowThreadProcessId(h, out pid);
    var t = new StringBuilder(512); GetWindowTextW(h,t,512);
    return string.Format("pid={0} '{1}'", pid, t);
  }
}
'@

. "E:\GNight\_staging\unreal_mcp_lib.ps1"

$e = Get-Process UnrealEditor -EA SilentlyContinue
if (-not $e) { Write-Output "editor not running"; return }
$epid = [uint32]$e.Id

Write-Output "=== enumerate the editor's visible top-level windows ==="
Add-Type -TypeDefinition @'
using System; using System.Text; using System.Collections.Generic; using System.Runtime.InteropServices;
public class Enum2 {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern int GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowTextW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  public static List<string> List(uint want) {
    var r = new List<string>();
    EnumWindows((h,l)=>{ uint pid; GetWindowThreadProcessId(h,out pid);
      if (pid==want && IsWindowVisible(h)) { var t=new StringBuilder(512); GetWindowTextW(h,t,512); r.Add(h.ToInt64().ToString()+"|"+t.ToString()); }
      return true;}, IntPtr.Zero);
    return r;
  }
}
'@
foreach ($w in [Enum2]::List($epid)) { Write-Output ("  hwnd|{0}" -f $w) }

# The PIE viewport window has a title that is NOT "NightWithGrandpa - Unreal Editor"
$pieHwnd = [IntPtr]::Zero
foreach ($w in [Enum2]::List($epid)) {
  $parts = $w -split '\|',2
  if ($parts[1] -and $parts[1] -notlike "*Unreal Editor*") { $pieHwnd = [IntPtr][int64]$parts[0]; Write-Output ("  -> PIE candidate hwnd={0} '{1}'" -f $parts[0], $parts[1]) }
}
if ($pieHwnd -eq [IntPtr]::Zero) { Write-Output "  no separate PIE window found" }

Write-Output ""
Write-Output "=== force foreground onto it ==="
[void][Win]::ForceForeground($pieHwnd)
Start-Sleep 2
Write-Output ("  foreground now: " + [Win]::Fg())

Write-Output ""
Write-Output "=== sample velocity while pressing W ==="
$cm = "/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight:PersistentLevel.GNCharacter_0.CharMoveComp"
$peak = 0.0
for ($i=1; $i -le 12; $i++) {
  Invoke-UE 'SlateInspectorToolset.SlateInspectorToolset' 'PressKey' @{ key="W" } | Out-Null
  Start-Sleep -Milliseconds 240
  $v = Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'get_properties' @{ instance=@{refPath=$cm}; properties=@("velocity") }
  $x = 0.0
  try { $x = [double](((($v | ConvertFrom-Json).returnValue) | ConvertFrom-Json).velocity.x) } catch {}
  if ([math]::Abs($x) -gt $peak) { $peak = [math]::Abs($x) }
  Write-Output ("  press {0,2}: velocity.x = {1}" -f $i, $x)
}
Write-Output ""
Write-Output ("  PEAK |velocity.x| = {0}" -f $peak)
if ($peak -gt 1.0) { Write-Output "  *** INPUT WORKS ***" } else { Write-Output "  still zero" }
