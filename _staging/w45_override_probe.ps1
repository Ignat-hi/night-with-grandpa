# w45_override_probe.ps1 -- is Saved/Config/Windows/Engine.ini read at all by the packaged build?
#
# The rotation check put GameDefaultMap=L_FactoryNight into that file and the build still rendered the
# park. Two explanations need different fixes:
#
#   (A) the file is not read, so the override mechanism is broken and the four maps cannot be shown in a
#       shipped build by this route;
#   (B) the file is read but GameDefaultMap specifically is ignored, and the archive is fine.
#
# A cvar settles it without interpretation: r.ScreenPercentage=10 renders a tiny buffer upscaled, which is
# unmistakable next to the same frame at 100. Both keys go into the SAME file in the SAME launch:
#
#   blocky frame -> the file IS read, so GameDefaultMap is what is being ignored  -> (B)
#   normal frame -> the file is NOT read, nothing in it was ever applied          -> (A)
#
# NOTE ON THIS FILE: it must not be a single line. An earlier version of this script was written with
# literal \n escapes, which made the whole file one comment line -- it parsed clean, exited 0, and
# printed nothing. A script that produces no output at all is a silent skip, not a pass.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Map = 'L_FactoryNight',
    [int]$SettleSeconds = 14
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class OV {
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }

    public static string Capture(IntPtr h, string path) {
        RECT cr;
        if (!GetClientRect(h, out cr)) return null;
        int w = cr.Right - cr.Left, hh = cr.Bottom - cr.Top;
        using (Bitmap bmp = new Bitmap(w, hh, PixelFormat.Format32bppArgb)) {
            using (Graphics g = Graphics.FromImage(bmp)) {
                IntPtr hdc = g.GetHdc();
                bool ok = PrintWindow(h, hdc, 2);
                g.ReleaseHdc(hdc);
                if (!ok) return null;
            }
            bmp.Save(path, ImageFormat.Png);
        }
        return path;
    }
}
"@

$gameDir = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $Exe))
$iniDir  = Join-Path $gameDir 'Saved\Config\Windows'
$iniPath = Join-Path $iniDir 'Engine.ini'
New-Item -ItemType Directory -Force -Path $iniDir | Out-Null

# r.ScreenPercentage was tried here first and proved to be a contaminated instrument: this project
# enables DLSS super resolution, which owns the render resolution and overrides ScreenPercentage, so a
# 10-percent buffer and a 100-percent buffer are indistinguishable. r.SetRes is used instead -- it
# resizes the window itself, which no upscaler can fake, and it is readable from GetClientRect without
# interpreting a single pixel.
$lines = @(
    '[/Script/EngineSettings.GameMapsSettings]'
    "GameDefaultMap=/Game/GrandpaNight/Maps/$Map.$Map"
    ''
    '[SystemSettings]'
    'r.SetRes=640x360w'
    'r.ScreenPercentage=10'
)
$text = ($lines -join "`r`n") + "`r`n"
[System.IO.File]::WriteAllText($iniPath, $text, (New-Object System.Text.UTF8Encoding($false)))
Write-Output "wrote $iniPath"
Get-Content $iniPath | ForEach-Object { "  | $_" }

Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
Start-Sleep -Seconds 2

$p = Start-Process -FilePath $Exe -ArgumentList @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash') -PassThru
$h = [IntPtr]::Zero
for ($i = 0; $i -lt 120; $i++) {
    Start-Sleep -Seconds 1
    $p.Refresh()
    if ($p.HasExited) { Write-Output 'EXITED_EARLY'; break }
    if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
}
if ($h -ne [IntPtr]::Zero) {
    Write-Output "window=$h title='$($p.MainWindowTitle)'"
    Write-Output "ini still present during the run: $(Test-Path $iniPath)"
    Start-Sleep -Seconds $SettleSeconds
    [OV]::SwitchToThisWindow($h, $true)
    Start-Sleep -Milliseconds 900
    $wr = New-Object OV+RECT; [void][OV]::GetWindowRect($h, [ref]$wr)
    $cr = New-Object OV+RECT; [void][OV]::GetClientRect($h, [ref]$cr)
    Write-Output "window rect: $($wr.Right - $wr.Left) x $($wr.Bottom - $wr.Top)  client: $($cr.Right - $cr.Left) x $($cr.Bottom - $cr.Top)"
    $img = [OV]::Capture($h, "E:\GNight\_staging\w45_override_$Map.png")
    Write-Output "capture=$img"
    $p.Refresh()
    Write-Output "alive=$(-not $p.HasExited)"
    if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
}

Start-Sleep -Seconds 1
Remove-Item -Path $iniPath -Force -ErrorAction SilentlyContinue
Write-Output "override removed: $(-not (Test-Path $iniPath))"
