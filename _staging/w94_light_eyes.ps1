# w94_light_eyes.ps1 -- packaged PIE eyes gate with the flashlight ON and a
# slow continuous camera turn, so Grandpa's approach MUST cross the lit beam.
# Grandpa's bearing is random each run, so framing luck is replaced by a sweep
# under light. Captures every ~1s from t+160 to t+280 (CHASE_2 + the post-beat
# wander that ends in Attack; w92 captured idle players at 190-254s).
$ErrorActionPreference = 'Continue'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class LightIn {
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
  $sc = [byte][LightIn]::MapVirtualKey($vk, 0)
  if ($down) { [LightIn]::keybd_event([byte]$vk, $sc, 0, [IntPtr]::Zero) }
  else       { [LightIn]::keybd_event([byte]$vk, $sc, [LightIn]::KU, [IntPtr]::Zero) }
}

function Turn([int]$px) {
  [LightIn]::SetCursorPos(960, 540) | Out-Null
  [LightIn]::mouse_event([LightIn]::LD, 0, 0, 0, [IntPtr]::Zero)
  Start-Sleep -Milliseconds 30
  $steps = 4
  $each = [int]($px / $steps)
  for ($i = 0; $i -lt $steps; $i++) {
    [LightIn]::mouse_event([LightIn]::MV, $each, 0, 0, [IntPtr]::Zero)
    Start-Sleep -Milliseconds 15
  }
  [LightIn]::mouse_event([LightIn]::LU, 0, 0, 0, [IntPtr]::Zero)
  Start-Sleep -Milliseconds 80
}

$exe = 'E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe'
$log = 'E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Saved\Logs\NightWithGrandpa.log'

Get-Process GrandpaNight -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

$p = Start-Process -FilePath $exe -PassThru
Start-Sleep -Seconds 13

[LightIn]::SetCursorPos(960, 225) | Out-Null
Start-Sleep -Milliseconds 250
[LightIn]::mouse_event([LightIn]::LD, 0, 0, 0, [IntPtr]::Zero)
Start-Sleep -Milliseconds 90
[LightIn]::mouse_event([LightIn]::LU, 0, 0, 0, [IntPtr]::Zero)
$playAt = Get-Date
Write-Output ("play {0}" -f $playAt.ToString('HH:mm:ss'))

Start-Sleep -Seconds 3
K 0x53 $true
Start-Sleep -Seconds 8
K 0x53 $false

# Flashlight ON (F = 0x46) and keep it on even if a beat toggles it: re-press
# once mid-run between chases.
K 0x46 $true; Start-Sleep -Milliseconds 80; K 0x46 $false
Write-Output ("walk+flashlight done {0}" -f (Get-Date).ToString('HH:mm:ss'))

$n = 0
while (((Get-Date) - $playAt).TotalSeconds -lt 290) {
  $el = ((Get-Date) - $playAt).TotalSeconds
  if ($el -ge 155) {
    Turn 80
    $name = 'E:\GNight\_staging\w94light_{0:D3}.png' -f $n
    Shot $name
    Write-Output ("shot {0} t+{1:N0}s" -f $name, $el)
    $n++
    if ($n -eq 40) { K 0x46 $true; Start-Sleep -Milliseconds 80; K 0x46 $false }
    Start-Sleep -Milliseconds 700
  } else {
    Start-Sleep -Seconds 3
  }
  $hit = Select-String -Path $log -Pattern 'night failed|night survived' -ErrorAction SilentlyContinue
  if ($hit) { Write-Output "night resolved"; break }
}

Start-Sleep -Seconds 3
Get-Process GrandpaNight -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Output "--- log evidence ---"
Select-String -Path $log -Pattern 'chase start|chase end|threat state ->|night failed|night survived' |
  ForEach-Object { $_.Line.Trim() } | Select-Object -Last 20
