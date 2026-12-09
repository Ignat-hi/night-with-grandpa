#requires -Version 5.1
<#
  W19 packaged-night driver over the archived Shipping build `_ship\W18`.

  WHY A PHASE DRIVER: the Shipping target compiles logging out
  (`Source/GrandpaNight.Target.cs`: NO_LOGGING), so `-abslog` produces nothing and
  every claim must rest on captured frames + process state. The driver is therefore
  the durable artifact: launch / shot / click / key / status / kill / watchdog.

  OWNED PATHS: this file, `_staging\roadmap\w19\packaged_night\**`,
  `_staging\roadmap\w19_packaged_night_receipt.md`. Nothing else is written.

  SAFETY: processes are tracked by PID in state.json and killed ONLY by that PID.
  A detached watchdog enforces the hard deadline even if the orchestrator dies.
  Never kills by name/wildcard.
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)]
  [ValidateSet('launch','shot','click','key','status','kill','watchdog')]
  [string]$Phase,
  [int]$X = -1,
  [int]$Y = -1,
  [string]$KeyName = '',
  [int]$HoldMs = 0,
  [int]$MaxRunSeconds = 720,
  [string]$Tag = ''
)

$ErrorActionPreference = 'Stop'

$Root      = 'E:\GNight\_staging\roadmap\w19\packaged_night'
$Exe       = 'E:\GNight\_ship\W18\Windows\GrandpaNight.exe'
$WorkDir   = 'E:\GNight\_ship\W18\Windows'
$StateFile = Join-Path $Root 'state.json'
$ShotsLog  = Join-Path $Root 'shots.jsonl'
$DriverLog = Join-Path $Root 'driver.log'
$WatchLog  = Join-Path $Root 'watchdog.log'
$AbsLog    = Join-Path $Root 'shipping_abslog.log'
$PwshExe   = 'C:\Program Files\PowerShell\7\pwsh.exe'
if (-not (Test-Path $PwshExe)) { $PwshExe = (Get-Process -Id $PID).Path }

Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public class W19Win32 {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint dwData, UIntPtr dwExtraInfo);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern int GetWindowTextLength(IntPtr hWnd);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr hWnd, StringBuilder text, int count);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr dwExtraInfo);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
}
"@
[W19Win32]::SetProcessDPIAware() | Out-Null

function Write-Log {
  param([string]$Message, [string]$LogFile = $DriverLog)
  $line = '[{0}] {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff'), $Message
  Add-Content -LiteralPath $LogFile -Value $line -Encoding utf8
  Write-Output $line
}

function Read-State {
  if (-not (Test-Path -LiteralPath $StateFile)) { throw "no state file: $StateFile (run -Phase launch first)" }
  return (Get-Content -LiteralPath $StateFile -Raw | ConvertFrom-Json)
}

function Save-State {
  param($State)
  $State | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $StateFile -Encoding utf8
}

function Test-PidAlive {
  param([int]$ProcId)
  if ($ProcId -le 0) { return $false }
  $p = Get-Process -Id $ProcId -ErrorAction SilentlyContinue
  return ($null -ne $p)
}

function Get-ForegroundInfo {
  $h = [W19Win32]::GetForegroundWindow()
  $n = [W19Win32]::GetWindowTextLength($h)
  $sb = New-Object System.Text.StringBuilder ($n + 4)
  [void][W19Win32]::GetWindowText($h, $sb, $sb.Capacity)
  return [ordered]@{ hwnd = $h.ToInt64(); title = $sb.ToString() }
}

function Get-RectForPid {
  param([int]$ProcId)
  $p = Get-Process -Id $ProcId -ErrorAction SilentlyContinue
  if ($null -eq $p -or $p.MainWindowHandle -eq 0) { return $null }
  $r = New-Object 'W19Win32+RECT'
  if (-not [W19Win32]::GetWindowRect($p.MainWindowHandle, [ref]$r)) { return $null }
  return [ordered]@{
    left = $r.Left; top = $r.Top; right = $r.Right; bottom = $r.Bottom
    width = ($r.Right - $r.Left); height = ($r.Bottom - $r.Top)
    hwnd = $p.MainWindowHandle.ToInt64()
  }
}

function Set-GameForeground {
  param([int]$ProcId)
  $p = Get-Process -Id $ProcId -ErrorAction SilentlyContinue
  if ($null -eq $p -or $p.MainWindowHandle -eq 0) { return $false }
  $h = $p.MainWindowHandle
  [void][W19Win32]::ShowWindow($h, 9)   # SW_RESTORE
  $fg = [W19Win32]::GetForegroundWindow()
  $fgThread = 0; $unused = 0
  if ($fg -ne [IntPtr]::Zero) { $fgThread = [W19Win32]::GetWindowThreadProcessId($fg, [ref]$unused) }
  $myThread = [W19Win32]::GetCurrentThreadId()
  $attached = $false
  if ($fgThread -ne 0 -and $fgThread -ne $myThread) {
    $attached = [W19Win32]::AttachThreadInput($myThread, $fgThread, $true)
  }
  [void][W19Win32]::BringWindowToTop($h)
  [void][W19Win32]::SetForegroundWindow($h)
  if ($attached) { [void][W19Win32]::AttachThreadInput($myThread, $fgThread, $false) }
  Start-Sleep -Milliseconds 300
  return ((Get-ForegroundInfo).hwnd -eq $h.ToInt64())
}

$VkMap = @{
  'W'=0x57; 'A'=0x41; 'S'=0x53; 'D'=0x44; 'E'=0x45; 'Q'=0x51; 'F'=0x46; 'C'=0x43
  'LSHIFT'=0xA0; 'LCTRL'=0xA2; 'SPACE'=0x20; 'ESC'=0x1B; 'ENTER'=0x0D
  'UP'=0x26; 'DOWN'=0x28; 'LEFT'=0x25; 'RIGHT'=0x27; 'TAB'=0x09
}

if ($Phase -eq 'launch') {
  New-Item -ItemType Directory -Force -Path $Root | Out-Null
  if (-not (Test-Path -LiteralPath $Exe)) { throw "exe missing: $Exe" }
  if (Test-Path -LiteralPath $StateFile) {
    $old = Read-State
    if ((Test-PidAlive ([int]$old.game_pid)) -or (Test-PidAlive ([int]$old.launcher_pid))) {
      throw "a previous run is still alive (launcher=$($old.launcher_pid) game=$($old.game_pid)); run -Phase kill first"
    }
  }
  $startEpoch = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
  $launcher = Start-Process -FilePath $Exe -WorkingDirectory $WorkDir -PassThru -ArgumentList @("-abslog=$AbsLog")
  Write-Log "launch: launcher_pid=$($launcher.Id) exe=$Exe workdir=$WorkDir abslog=$AbsLog"

  $gamePid = 0
  $deadline = (Get-Date).AddSeconds(90)
  while ((Get-Date) -lt $deadline -and $gamePid -eq 0) {
    $child = Get-CimInstance Win32_Process -Filter "Name='GrandpaNight-Win64-Shipping.exe'" -ErrorAction SilentlyContinue |
      Where-Object { $_.ParentProcessId -eq $launcher.Id } | Select-Object -First 1
    if ($null -ne $child) { $gamePid = [int]$child.ProcessId; break }
    Start-Sleep -Milliseconds 500
  }
  if ($gamePid -eq 0) {
    $cand = Get-CimInstance Win32_Process -Filter "Name='GrandpaNight-Win64-Shipping.exe'" -ErrorAction SilentlyContinue |
      Where-Object { $_.CreationDate -ge (Get-Date).AddSeconds(-120) } | Select-Object -First 1
    if ($null -ne $cand) { $gamePid = [int]$cand.ProcessId }
  }
  Write-Log "launch: game_pid=$gamePid (launcher alive=$(Test-PidAlive $launcher.Id))"

  $rect = $null
  if ($gamePid -ne 0) {
    $deadline = (Get-Date).AddSeconds(120)
    while ((Get-Date) -lt $deadline) {
      $rect = Get-RectForPid -ProcId $gamePid
      if ($null -ne $rect -and $rect.width -gt 0) { break }
      if (-not (Test-PidAlive $gamePid)) { $rect = $null; break }
      Start-Sleep -Milliseconds 500
    }
  }
  Write-Log "launch: window_rect=$($rect | ConvertTo-Json -Compress)"

  $deadlineUtc = [DateTimeOffset]::FromUnixTimeSeconds($startEpoch).AddSeconds($MaxRunSeconds).ToString('o')
  $watchdog = Start-Process -FilePath $PwshExe -PassThru -WindowStyle Hidden -ArgumentList @(
    '-NoProfile','-ExecutionPolicy','Bypass','-File', $PSCommandPath,
    '-Phase','watchdog','-MaxRunSeconds', $MaxRunSeconds
  )

  $state = [ordered]@{
    launcher_pid = $launcher.Id
    game_pid     = $gamePid
    game_hwnd    = if ($null -ne $rect) { $rect.hwnd } else { 0 }
    window_rect  = $rect
    launch_epoch = $startEpoch
    launched_utc = [DateTimeOffset]::FromUnixTimeSeconds($startEpoch).ToString('o')
    deadline_utc = $deadlineUtc
    max_run_s    = $MaxRunSeconds
    exe          = $Exe
    workdir      = $WorkDir
    abslog       = $AbsLog
    watchdog_pid = $watchdog.Id
    phase        = 'launched'
  }
  Save-State $state
  [ordered]@{ ok = $true; launcher_pid = $launcher.Id; game_pid = $gamePid; window_rect = $rect; deadline_utc = $deadlineUtc; watchdog_pid = $watchdog.Id } | ConvertTo-Json -Depth 6
  exit 0
}

if ($Phase -eq 'shot') {
  New-Item -ItemType Directory -Force -Path $Root | Out-Null
  $state = Read-State
  $gamePid = [int]$state.game_pid
  $alive = Test-PidAlive $gamePid
  $rect = $null
  if ($alive) { $rect = Get-RectForPid -ProcId $gamePid }
  if ($null -eq $rect -and $null -ne $state.window_rect) { $rect = $state.window_rect }
  if ($null -eq $rect -or [int]$rect.width -le 0 -or [int]$rect.height -le 0) {
    $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $rect = [ordered]@{ left = $b.X; top = $b.Y; right = ($b.X + $b.Width); bottom = ($b.Y + $b.Height); width = $b.Width; height = $b.Height; hwnd = 0 }
  }
  $stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
  $name = if ($Tag) { "frame_${stamp}_${Tag}.png" } else { "frame_${stamp}.png" }
  $path = Join-Path $Root $name
  $bmp = New-Object System.Drawing.Bitmap ([int]$rect.width), ([int]$rect.height)
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  try {
    $g.CopyFromScreen([int]$rect.left, [int]$rect.top, 0, 0, ([System.Drawing.Size]::new([int]$rect.width, [int]$rect.height)))
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
  } finally {
    $g.Dispose(); $bmp.Dispose()
  }
  $fg = Get-ForegroundInfo
  $nowEpoch = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
  $rec = [ordered]@{
    file = $path; utc = [DateTimeOffset]::UtcNow.ToString('o'); epoch = $nowEpoch
    elapsed_s = ($nowEpoch - [int64]$state.launch_epoch)
    game_pid = $gamePid; game_alive = $alive; foreground = $fg.title; foreground_hwnd = $fg.hwnd
    rect = $rect; tag = $Tag; abslog_exists = (Test-Path -LiteralPath $state.abslog)
  }
  Add-Content -LiteralPath $ShotsLog -Value ($rec | ConvertTo-Json -Compress) -Encoding utf8
  Write-Output ($rec | ConvertTo-Json -Depth 6)
  exit 0
}

if ($Phase -eq 'click') {
  $state = Read-State
  $gamePid = [int]$state.game_pid
  if (-not (Test-PidAlive $gamePid)) { throw "game pid $gamePid is not alive" }
  if ($X -lt 0 -or $Y -lt 0) { throw "click needs -X and -Y (screen coordinates)" }
  $focused = Set-GameForeground -ProcId $gamePid
  Start-Sleep -Milliseconds 200
  [void][W19Win32]::SetCursorPos($X, $Y)
  Start-Sleep -Milliseconds 150
  [W19Win32]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)   # LEFTDOWN
  Start-Sleep -Milliseconds 80
  [W19Win32]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)   # LEFTUP
  Start-Sleep -Milliseconds 250
  $fg = Get-ForegroundInfo
  Write-Log "click: at=($X,$Y) foreground_reached=$focused foreground_after='$($fg.title)' game_alive=$(Test-PidAlive $gamePid)"
  [ordered]@{ ok = $true; clicked = @($X, $Y); foreground_reached = $focused; foreground_after = $fg.title } | ConvertTo-Json
  exit 0
}

if ($Phase -eq 'key') {
  $state = Read-State
  $gamePid = [int]$state.game_pid
  if (-not (Test-PidAlive $gamePid)) { throw "game pid $gamePid is not alive" }
  $vkName = $KeyName.ToUpperInvariant()
  if (-not $VkMap.ContainsKey($vkName)) { throw "unknown key '$KeyName'; known: $($VkMap.Keys -join ', ')" }
  $vk = [byte]$VkMap[$vkName]
  $focused = Set-GameForeground -ProcId $gamePid
  Start-Sleep -Milliseconds 200
  [W19Win32]::keybd_event($vk, 0, 0, [UIntPtr]::Zero)
  if ($HoldMs -gt 0) { Start-Sleep -Milliseconds $HoldMs }
  [W19Win32]::keybd_event($vk, 0, 0x0002, [UIntPtr]::Zero)
  $fg = Get-ForegroundInfo
  Write-Log "key: $vkName hold_ms=$HoldMs foreground_reached=$focused foreground_after='$($fg.title)' game_alive=$(Test-PidAlive $gamePid)"
  [ordered]@{ ok = $true; key = $vkName; hold_ms = $HoldMs; foreground_reached = $focused } | ConvertTo-Json
  exit 0
}

if ($Phase -eq 'status') {
  $state = Read-State
  $gamePid = [int]$state.game_pid
  $launcherPid = [int]$state.launcher_pid
  $gameAlive = Test-PidAlive $gamePid
  $launcherAlive = Test-PidAlive $launcherPid
  $rect = $null
  if ($gameAlive) { $rect = Get-RectForPid -ProcId $gamePid }
  $nowEpoch = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
  [ordered]@{
    ok = $true
    game_pid = $gamePid; game_alive = $gameAlive
    launcher_pid = $launcherPid; launcher_alive = $launcherAlive
    elapsed_s = ($nowEpoch - [int64]$state.launch_epoch)
    max_run_s = [int]$state.max_run_s
    deadline_utc = $state.deadline_utc
    window_rect = $rect
    foreground = (Get-ForegroundInfo).title
    abslog_exists = (Test-Path -LiteralPath $state.abslog)
  } | ConvertTo-Json -Depth 6
  exit 0
}

if ($Phase -eq 'kill') {
  if (-not (Test-Path -LiteralPath $StateFile)) { Write-Output '{"ok":true,"note":"no state file; nothing to kill"}'; exit 0 }
  $state = Read-State
  $killed = @()
  foreach ($p in @([int]$state.game_pid, [int]$state.launcher_pid, [int]$state.watchdog_pid)) {
    if ($p -gt 0 -and (Test-PidAlive $p)) {
      Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
      $killed += $p
    }
  }
  $deadline = (Get-Date).AddSeconds(15)
  while ((Get-Date) -lt $deadline) {
    $remaining = @($killed | Where-Object { Test-PidAlive $_ })
    if ($remaining.Count -eq 0) { break }
    Start-Sleep -Milliseconds 500
  }
  $stillAlive = @($killed | Where-Object { Test-PidAlive $_ })
  $leftovers = @(Get-CimInstance Win32_Process -Filter "Name='GrandpaNight.exe' OR Name='GrandpaNight-Win64-Shipping.exe'" -ErrorAction SilentlyContinue |
    Select-Object ProcessId, Name, ParentProcessId)
  Write-Log "kill: recorded_killed=$($killed -join ',') still_alive=$($stillAlive -join ',') leftovers=$($leftovers.Count)"
  [ordered]@{ ok = ($stillAlive.Count -eq 0); killed = $killed; still_alive = $stillAlive; leftover_processes = $leftovers } | ConvertTo-Json -Depth 6
  exit 0
}

if ($Phase -eq 'watchdog') {
  Start-Sleep -Seconds 5
  if (-not (Test-Path -LiteralPath $StateFile)) { exit 0 }
  try { $state = Read-State } catch { exit 0 }
  $deadline = [DateTimeOffset]::FromUnixTimeSeconds([int64]$state.launch_epoch).AddSeconds($MaxRunSeconds).LocalDateTime
  Write-Log "watchdog: armed deadline=$($deadline.ToString('o')) game_pid=$($state.game_pid) launcher_pid=$($state.launcher_pid)" $WatchLog
  while ($true) {
    Start-Sleep -Seconds 5
    $gameAlive = Test-PidAlive ([int]$state.game_pid)
    $launcherAlive = Test-PidAlive ([int]$state.launcher_pid)
    if (-not $gameAlive -and -not $launcherAlive) {
      Write-Log 'watchdog: both recorded processes gone; exiting' $WatchLog
      exit 0
    }
    if ((Get-Date) -ge $deadline) {
      Write-Log "watchdog: DEADLINE hit; killing game_pid=$($state.game_pid) launcher_pid=$($state.launcher_pid)" $WatchLog
      foreach ($p in @([int]$state.game_pid, [int]$state.launcher_pid)) {
        if (Test-PidAlive $p) { Stop-Process -Id $p -Force -ErrorAction SilentlyContinue }
      }
      exit 0
    }
  }
}
