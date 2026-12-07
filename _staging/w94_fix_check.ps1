# w94_fix_check.ps1 -- visual verification for the reimported antagonist.
# Same pattern as w93_lure_run.ps1: fixed input, fixed capture times.
# The dev build opens the menu; Play is at (960, 225). We walk 8 s of S like run E,
# then wait for CHASE_1 (clock-1.00h = 60 s after Play). Grandpa homes onto the
# player after the lure, then we capture a close frame and a far frame.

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

[LureIn]::SetCursorPos(960, 225) | Out-Null
Start-Sleep -Milliseconds 250
[LureIn]::mouse_event([LureIn]::LD, 0, 0, 0, [IntPtr]::Zero)
Start-Sleep -Milliseconds 90
[LureIn]::mouse_event([LureIn]::LU, 0, 0, 0, [IntPtr]::Zero)
$playAt = Get-Date
Write-Output ("play {0}" -f $playAt.ToString('HH:mm:ss'))

Start-Sleep -Seconds 3
K 0x53 $true
Start-Sleep -Seconds 8
K 0x53 $false
Write-Output ("walk done {0}" -f (Get-Date).ToString('HH:mm:ss'))

$due = 68
while (((Get-Date) - $playAt).TotalSeconds -lt $due) { Start-Sleep -Milliseconds 250 }
Shot 'E:\GNight\_staging\w94_fix_open.png'
Write-Output ("shot 1 {0} (t+{1:N0}s)" -f (Get-Date).ToString('HH:mm:ss'), ((Get-Date) - $playAt).TotalSeconds)

$due = 95
while (((Get-Date) - $playAt).TotalSeconds -lt $due) { Start-Sleep -Milliseconds 250 }
Shot 'E:\GNight\_staging\w94_fix_chase.png'
Write-Output ("shot 2 {0} (t+{1:N0}s)" -f (Get-Date).ToString('HH:mm:ss'), ((Get-Date) - $playAt).TotalSeconds)

Start-Sleep -Seconds 3
Get-Process GrandpaNight -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Output "--- log evidence ---"
Select-String -Path $log -Pattern 'threat anim play|threat state ->|chase lure|night failed|night survived|mesh already v43|mesh swap' |
  ForEach-Object { $_.Line.Trim() } | Select-Object -Last 40
