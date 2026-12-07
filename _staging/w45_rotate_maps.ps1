# w45_rotate_maps.ps1 -- prove each authored map loads and renders in the PACKAGED build.
#
# Shipping blanks the command line (GameInstance.cpp:642-645), so a map URL is impossible. The one
# supported way in is the user override file, Saved/Config/Windows/Engine.ini, which the packaged build
# reads over its own DefaultEngine.ini:
#
#   [/Script/EngineSettings.GameMapsSettings]
#   GameDefaultMap=/Game/GrandpaNight/Maps/<Map>.<Map>
#
# That makes this the only instrument that can show a level other than the park in a shipped build. Each
# level is captured with PrintWindow after the front end is up, and the frames are then diffed against
# each other: four different levels must give four visually different frames. A capture that is
# identical to the park's would be the classic silent failure -- the override ignored, the park loaded
# again, and a screenshot that looks plausible because the park is a night level too.
#
# The override file is removed at the end AND on every failure path, because leaving it behind would
# silently change what the next launch renders.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$Tag = 'rotate',
    [int]$SettleSeconds = 12,
    [string]$SavedConfigDir = '',
    [string[]]$Maps = @('L_FactoryNight', 'L_TowerNight', 'L_HomeDawn'),
    # A Development archive can keep one engine log per map. That turns the
    # rotation from "four frames differ" into "four levels loaded with nothing
    # missing", which is the question a cook gap raises: a mesh that never made
    # it into the pak renders as nothing and logs SkipPackage, and pixels alone
    # cannot tell that from a dark corner of the scene.
    [string]$AbsLogDir = ''
)

Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class RM {
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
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

    // Scene region only (client y 320..700): the menu band is identical on every level, so counting it
    // would mask two levels that render the same scene.
    public static long Diff(string pa, string pb, int x0, int x1, int y0, int y1) {
        using (Bitmap a = new Bitmap(pa))
        using (Bitmap b = new Bitmap(pb)) {
            int w = Math.Min(a.Width, b.Width), h = Math.Min(a.Height, b.Height);
            if (x1 > w) x1 = w; if (y1 > h) y1 = h;
            Rectangle rect = new Rectangle(0, 0, w, h);
            BitmapData da = a.LockBits(rect, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            BitmapData db = b.LockBits(rect, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
            int stride = da.Stride;
            byte[] ba = new byte[stride * h]; byte[] bb = new byte[stride * h];
            Marshal.Copy(da.Scan0, ba, 0, ba.Length);
            Marshal.Copy(db.Scan0, bb, 0, bb.Length);
            a.UnlockBits(da); b.UnlockBits(db);
            long diff = 0;
            for (int y = y0; y < y1; y++) {
                int row = y * stride;
                for (int x = x0; x < x1; x++) {
                    int i = row + x * 4;
                    if (Math.Abs(ba[i]-bb[i]) + Math.Abs(ba[i+1]-bb[i+1]) + Math.Abs(ba[i+2]-bb[i+2]) > 8) diff++;
                }
            }
            return diff;
        }
    }
}
"@

$gameDir  = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $Exe))
# THE SAVED-CONFIG ROOT IS NOT THE GAME DIRECTORY. Measured on this archive: launching the packaged exe
# creates %LOCALAPPDATA%\NightWithGrandpa\Saved\Config\Windows\GameUserSettings.ini, and creates nothing
# under <GameDir>\Saved. An override written to <GameDir>\Saved\Config\Windows\Engine.ini is therefore
# never read -- the build renders exactly as before, which reads as "the override mechanism is broken"
# when the real fault is the path. This parameter is where UE actually looks for a packaged build.
$iniDir   = if ($SavedConfigDir) { $SavedConfigDir } else { Join-Path $env:LOCALAPPDATA 'NightWithGrandpa\Saved\Config\Windows' }
$iniPath  = Join-Path $iniDir 'Engine.ini'
$shots    = "E:\GNight\_staging\w45_$Tag"
New-Item -ItemType Directory -Force -Path $shots | Out-Null
Write-Output "saved-config dir: $iniDir"

function Stop-Game {
    Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like '*Grandpa*' } | Stop-Process -Force
    Start-Sleep -Seconds 2
}

function Clear-Override {
    if (Test-Path $iniPath) { Remove-Item -Path $iniPath -Force }
}

# Park first: it is the default map, so it is the control that proves the override is what changes the
# scene and not something else in the launch.
$captures = [ordered]@{}
$targets = @('L_ParkNight') + $Maps

try {
    foreach ($map in $targets) {
        Stop-Game
        if ($map -eq 'L_ParkNight') {
            Clear-Override
            Write-Output ''
            Write-Output "--- $map (default map, no override) ---"
        } else {
            New-Item -ItemType Directory -Force -Path $iniDir | Out-Null
            $ini = "[/Script/EngineSettings.GameMapsSettings]`r`nGameDefaultMap=/Game/GrandpaNight/Maps/$map.$map`r`n"
            [System.IO.File]::WriteAllText($iniPath, $ini, (New-Object System.Text.UTF8Encoding($false)))
            Write-Output ''
            Write-Output "--- $map (override written to $iniPath) ---"
        }

        $launchArgs = @('-windowed', '-ResX=1280', '-ResY=720', '-nosplash')
        if ($AbsLogDir -ne '') {
            New-Item -ItemType Directory -Force -Path $AbsLogDir | Out-Null
            $mapLog = Join-Path $AbsLogDir ("w45_$Tag`_$map.log")
            if (Test-Path $mapLog) { Remove-Item $mapLog -Force }
            $launchArgs += ("-abslog=" + $mapLog)
        }
        $p = Start-Process -FilePath $Exe -ArgumentList $launchArgs -PassThru
        $h = [IntPtr]::Zero
        for ($i = 0; $i -lt 120; $i++) {
            Start-Sleep -Seconds 1
            $p.Refresh()
            if ($p.HasExited) { break }
            if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle; break }
        }
        if ($p.HasExited) {
            Write-Output "  the process exited before a window appeared -- map did not load"
            $captures[$map] = $null
            continue
        }
        if ($h -eq [IntPtr]::Zero) {
            Write-Output '  no window handle'
            $captures[$map] = $null
            Stop-Process -Id $p.Id -Force
            continue
        }
        Start-Sleep -Seconds $SettleSeconds
        [RM]::SwitchToThisWindow($h, $true)
        Start-Sleep -Milliseconds 900
        $img = [RM]::Capture($h, "$shots`_$map.png")
        Write-Output "  title='$($p.MainWindowTitle)' capture=$img"
        $captures[$map] = $img
        Stop-Process -Id $p.Id -Force
        Start-Sleep -Seconds 1
    }
}
finally {
    Stop-Game
    Clear-Override
    Write-Output ''
    Write-Output "override removed: $(-not (Test-Path $iniPath))"
}

Write-Output ''
Write-Output '=== pairwise scene diff (client y 320..700, region 1280x380 = 486400 px) ==='
$names = @($captures.Keys)
for ($i = 0; $i -lt $names.Count; $i++) {
    for ($j = $i + 1; $j -lt $names.Count; $j++) {
        $a = $captures[$names[$i]]
        $b = $captures[$names[$j]]
        if ($a -and $b -and (Test-Path $a) -and (Test-Path $b)) {
            $d = [RM]::Diff($a, $b, 0, 1280, 320, 700)
            Write-Output ("  {0,-16} vs {1,-16}: {2} px" -f $names[$i], $names[$j], $d)
        } else {
            Write-Output ("  {0,-16} vs {1,-16}: capture missing" -f $names[$i], $names[$j])
        }
    }
}

if ($AbsLogDir -ne '') {
    Write-Output ''
    Write-Output '=== content gaps per map (engine log scan) ==='
    foreach ($map in $targets) {
        $mapLog = Join-Path $AbsLogDir ("w45_$Tag" + "_" + $map + ".log")
        if (-not (Test-Path $mapLog)) {
            Write-Output ("  {0,-16} NO LOG at {1}" -f $map, $mapLog)
            continue
        }
        $lines = [System.IO.File]::ReadAllLines($mapLog)
        $hits = @($lines | Where-Object { $_ -match 'SkipPackage|Failed to find object|Failed to read file|cannot read ' })
        Write-Output ("  {0,-16} log_lines={1,-6} gap_lines={2}" -f $map, $lines.Count, $hits.Count)
        foreach ($h in ($hits | Select-Object -First 12)) {
            Write-Output ("      " + $h.Trim())
        }
    }
}
