# w94_anim_eyes.ps1 -- packaged PIE eyes gate with a camera sweep.
# Grandpa's approach bearing is random each run, so the player turns in place
# during both chases (mouse drags) while screenshots land every ~4s. The sweep
# guarantees he crosses the frame during Charge/Attack instead of needing luck.
$ErrorActionPreference = 'Continue'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class AnimIn {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,IntPtr e);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk,byte scan,uint flags,IntPtr extra);
  [DllImport("user32.dll")] public static extern uint MapVirtualKey(uint code,uint map);
  public const uint MV=0x01, LD=0x02, LU=0x04, KU=0x02;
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
  $sc = [byte][AnimIn]::MapVirtualKey($vk, 0)
  if ($down) { [AnimIn]::keybd_event([byte]$vk, $sc, 0, [IntPtr]::Zero) }
  else       { [AnimIn]::keybd_event([byte]$vk, $sc, [AnimIn]::KU, [IntPtr]::Zero) }
}

function Turn([int]$px) {
  [AnimIn]::SetCursorPos(960, 540) | Out-Null
  Start-Sleep -Milliseconds 80
  [AnimIn]::mouse_event([AnimIn]::LD, 0, 0, 0, [IntPtr]::Zero)
  Start-Sleep -Milliseconds 40
  $steps = 8
  $each = [int]($px / $steps)
  for ($i = 0; $i -lt $steps; $i++) {
    [AnimIn]::mouse_event([AnimIn]::MV, $each, 0, 0, [IntPtr]::Zero)
    Start-Sleep -Milliseconds 20
  }
  [AnimIn]::mouse_event([AnimIn]::LU, 0, 0, 0, [IntPtr]::Zero)
  Start-Sleep -Milliseconds 120
}

$exe = 'E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe'
$log = 'E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Saved\Logs\NightWithGrandpa.log'

Get-Process GrandpaNight -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

$p = Start-Process -FilePath $exe -PassThru
Start-Sleep -Seconds 13

[AnimIn]::SetCursorPos(960, 225) | Out-Null
Start-Sleep -Milliseconds 250
[AnimIn]::mouse_event([AnimIn]::LD, 0, 0, 0, [IntPtr]::Zero)
Start-Sleep -Milliseconds 90
[AnimIn]::mouse_event([AnimIn]::LU, 0, 0, 0, [IntPtr]::Zero)
$playAt = Get-Date
Write-Output ("play {0}" -f $playAt.ToString('HH:mm:ss'))

Start-Sleep -Seconds 3
K 0x53 $true
Start-Sleep -Seconds 8
K 0x53 $false
Write-Output ("walk done {0}" -f (Get-Date).ToString('HH:mm:ss'))

# Sweep: keep turning right in ~200px drags from t+60 to t+230, shot every 2nd drag.
$drag = 0
$shot = 0
while (((Get-Date) - $playAt).TotalSeconds -lt 235) {
  $el = ((Get-Date) - $playAt).TotalSeconds
  if ($el -ge 58) {
    Turn 220
    $drag++
    if ($drag % 2 -eq 0) {
      $name = 'E:\GNight\_staging\w94anim_{0:D3}.png' -f $shot
      Shot $name
      Write-Output ("shot {0} t+{1:N0}s drag={2}" -f $name, $el, $drag)
      $shot++
    }
  } else {
    Start-Sleep -Seconds 2
  }
  $hit = Select-String -Path $log -Pattern 'night failed|night survived' -ErrorAction SilentlyContinue
  if ($hit) { Write-Output "night resolved"; break }
}

Start-Sleep -Seconds 3
Get-Process GrandpaNight -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Output "--- log evidence ---"
Select-String -Path $log -Pattern 'threat anim play|threat state ->|chase start|chase end|chase lure|night failed|night survived|mesh swapped' |
  ForEach-Object { $_.Line.Trim() } | Select-Object -Last 40
