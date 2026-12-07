# w94_pie_eyes.ps1 -- packaged PIE eyes gate for the rebuilt mesh.
# Same input pattern as w94_fix_check.ps1 (Play, S 8s, hands off), but captures
# every 10s from t+60 so the Charge approach MUST cross the frame, instead of
# two fixed times that both faced away. Stops on capture (log: night failed) or
# after 17 shots. Grandpa Charge covers ~3km per beat; the idle capture came at
# 190-254s in w92, so t+200 is enough for the close frames.
$ErrorActionPreference = 'Continue'

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class PieIn {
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
  $sc = [byte][PieIn]::MapVirtualKey($vk, 0)
  if ($down) { [PieIn]::keybd_event([byte]$vk, $sc, 0, [IntPtr]::Zero) }
  else       { [PieIn]::keybd_event([byte]$vk, $sc, [PieIn]::KU, [IntPtr]::Zero) }
}

$exe = 'E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe'
$log = 'E:\GNight\_ship\Beta1Dev\Windows\NightWithGrandpa\Saved\Logs\NightWithGrandpa.log'

Get-Process GrandpaNight -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

$p = Start-Process -FilePath $exe -PassThru
Start-Sleep -Seconds 13

[PieIn]::SetCursorPos(960, 225) | Out-Null
Start-Sleep -Milliseconds 250
[PieIn]::mouse_event([PieIn]::LD, 0, 0, 0, [IntPtr]::Zero)
Start-Sleep -Milliseconds 90
[PieIn]::mouse_event([PieIn]::LU, 0, 0, 0, [IntPtr]::Zero)
$playAt = Get-Date
Write-Output ("play {0}" -f $playAt.ToString('HH:mm:ss'))

Start-Sleep -Seconds 3
K 0x53 $true
Start-Sleep -Seconds 8
K 0x53 $false
Write-Output ("walk done {0}" -f (Get-Date).ToString('HH:mm:ss'))

$n = 0
while (((Get-Date) - $playAt).TotalSeconds -lt 220) {
  Start-Sleep -Seconds 10
  $t = [int]((Get-Date) - $playAt).TotalSeconds
  $name = 'E:\GNight\_staging\w94pie_{0:D3}.png' -f $n
  Shot $name
  Write-Output ("shot {0} t+{1}s" -f $name, $t)
  $n++
  $hit = Select-String -Path $log -Pattern 'night failed|night survived' -ErrorAction SilentlyContinue
  if ($hit) { Write-Output "night resolved"; break }
}

Start-Sleep -Seconds 3
Get-Process GrandpaNight -ErrorAction SilentlyContinue | Stop-Process -Force
Write-Output "--- log evidence ---"
Select-String -Path $log -Pattern 'threat anim play|threat state ->|chase start|chase end|chase lure|night failed|night survived|mesh swapped' |
  ForEach-Object { $_.Line.Trim() } | Select-Object -Last 40
