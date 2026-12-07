# w94_catch_eyes.ps1 -- force a capture and screenshot the jumpscare.
# Same input as the caught w94_fix_check run (Play, S 8s, hands off). Captures
# every 3s from t+180 to t+280 (the 190-254s capture window from w92) so the
# jumpscare/Attack frames MUST land. Stops on night failed/survived.
$ErrorActionPreference = 'Continue'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class CatchIn {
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
  $sc = [byte][CatchIn]::MapVirtualKey($vk, 0)
  if ($down) { [CatchIn]::keybd_event([byte]$vk, $sc, 0, [IntPtr]::Zero) }
  else       { [CatchIn]::keybd_event([byte]$vk, $sc, [CatchIn]::KU, [IntPtr]::Zero) }
}

$exe = 'E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe'
$log = 'E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Saved\Logs\NightWithGrandpa.log'

Get-Process GrandpaNight -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

$p = Start-Process -FilePath $exe -PassThru
Start-Sleep -Seconds 13

[CatchIn]::SetCursorPos(960, 225) | Out-Null
Start-Sleep -Milliseconds 250
[CatchIn]::mouse_event([CatchIn]::LD, 0, 0, 0, [IntPtr]::Zero)
Start-Sleep -Milliseconds 90
[CatchIn]::mouse_event([CatchIn]::LU, 0, 0, 0, [IntPtr]::Zero)
$playAt = Get-Date
Write-Output ("play {0}" -f $playAt.ToString('HH:mm:ss'))

Start-Sleep -Seconds 3
K 0x53 $true
Start-Sleep -Seconds 8
K 0x53 $false
Write-Output ("walk done {0}" -f (Get-Date).ToString('HH:mm:ss'))

$n = 0
while (((Get-Date) - $playAt).TotalSeconds -lt 300) {
  $el = ((Get-Date) - $playAt).TotalSeconds
  if ($el -ge 175) {
    $name = 'E:\GNight\_staging\w94catch_{0:D3}.png' -f $n
    Shot $name
    Write-Output ("shot {0} t+{1:N0}s" -f $name, $el)
    $n++
    Start-Sleep -Seconds 3
  } else {
    Start-Sleep -Seconds 5
  }
  $hit = Select-String -Path $log -Pattern 'night failed|night survived' -ErrorAction SilentlyContinue
  if ($hit) { Write-Output "night resolved"; break }
}

Start-Sleep -Seconds 3
Get-Process GrandpaNight -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Output "--- log evidence ---"
Select-String -Path $log -Pattern 'threat state -> Attack|threat anim play.*Grab|chase end|night failed' |
  ForEach-Object { $_.Line.Trim() } | Select-Object -Last 12
