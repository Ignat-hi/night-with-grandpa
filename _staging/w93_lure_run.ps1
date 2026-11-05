# w93_lure_run.ps1 -- does a chase beat actually hunt a silent player?
#
# Run E (w92) proved the opposite of gameplay: walk 19 m back from the spawn,
# stand still, and win the night. This run repeats that exact input against a
# build that emits the beat's lure, and reads the chase lines.
#
# Input is the whole experiment, so it is fixed: 8 s of S from the authored
# spawn (the same walk that produced player=(0,-2912) in run E), then nothing.
# CHASE_1 opens at clock-1.00h = 60 s. The run watches 110 s, which covers the
# beat plus its resolution.

$ErrorActionPreference = 'Continue'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class LureIn {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,IntPtr e);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte scan,uint flags,IntPtr extra);
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint code,uint map);
  public const uint LD=0x02, LU=0x04, KU=0x02;
}
"@
Add-Type -AssemblyName System.Windows.Forms,System.Drawing

function Shot($path) {
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
  $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
}

function K($vk, [bool]$down) {
  $sc = [byte][LureIn]::MapVirtualKey($vk, 0)
  if ($down) { [LureIn]::keybd_event([byte]$vk, $sc, 0, [IntPtr]::Zero) }
  else       { [LureIn]::keybd_event([byte]$vk, $sc, [LureIn]::KU, [IntPtr]::Zero) }
}

$exe = 'E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe'
$log = 'E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Saved\Logs\NightWithGrandpa.log'

Get-Process GrandpaNight -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

$p = Start-Process -FilePath $exe -PassThru
Start-Sleep -Seconds 13

# Click Play.
[LureIn]::SetCursorPos(960, 225) | Out-Null
Start-Sleep -Milliseconds 250
[LureIn]::mouse_event([LureIn]::LD, 0, 0, 0, [IntPtr]::Zero)
Start-Sleep -Milliseconds 90
[LureIn]::mouse_event([LureIn]::LU, 0, 0, 0, [IntPtr]::Zero)
$playAt = Get-Date
Write-Output ("play {0}" -f $playAt.ToString('HH:mm:ss'))

# The run E walk: 8 s of S, then hands off the keyboard for the rest of the night.
Start-Sleep -Seconds 3
K 0x53 $true
Start-Sleep -Seconds 8
K 0x53 $false
Write-Output ("walk done {0}" -f (Get-Date).ToString('HH:mm:ss'))

# CHASE_1 opens 60 s after Play. Capture 8 s in, and again 25 s later.
$due = 68
while (((Get-Date) - $playAt).TotalSeconds -lt $due) { Start-Sleep -Milliseconds 250 }
Shot 'E:\GNight\_staging\w93_lure_chase1_open.png'
Write-Output ("shot 1 {0} (t+{1:N0}s)" -f (Get-Date).ToString('HH:mm:ss'), ((Get-Date) - $playAt).TotalSeconds)

$due = 95
while (((Get-Date) - $playAt).TotalSeconds -lt $due) { Start-Sleep -Milliseconds 250 }
Shot 'E:\GNight\_staging\w93_lure_chase1_late.png'
Write-Output ("shot 2 {0} (t+{1:N0}s)" -f (Get-Date).ToString('HH:mm:ss'), ((Get-Date) - $playAt).TotalSeconds)

Write-Output "--- log evidence ---"
Select-String -Path $log -Pattern 'chase lure|chase start|chase end|threat state ->|threat move request|night failed|night survived' |
  ForEach-Object { $_.Line.Trim() } | Select-Object -Last 30
