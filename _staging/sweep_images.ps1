<#
  SWEEP: mechanically triage every level render on disk, then hand a shortlist
  to a visual reviewer.

  WHY A MECHANICAL PASS FIRST. Reading 279 PNGs one at a time through the eyes
  gate costs more than the whole project has spent on some of these claims, and
  most of the 279 are iteration debris from earlier sessions. So this script does
  what arithmetic CAN decide - is the frame empty, is it near-black, is it one
  flat colour - and only the survivors are looked at. Eyes gate the screen; this
  gates the queue.

  THE METRICS, and the trap in each:

  - near_black_pct: fraction of sampled pixels with luma < 2. A frame that is
    mostly <2 is empty OR badly under-exposed, and those two are NOT the same
    claim - see Research\CAPTURE_EXPOSURE_ARTIFACT.md, where 86.7-89% "pure
    black" in the park was measured to be an exposure artefact. Flagged, never
    called a defect.
  - flat_pct: fraction of sampled pixels equal to the single most common colour.
    A capture of nothing but sky is BRIGHT and perfectly flat, which is why
    avg_rgb alone cannot judge a frame - one of the tower captures came back
    avgRGB(143,156) and was an empty sky with no geometry at all.
  - file_bytes: a very small PNG is a strong hint of low entropy, i.e. an empty
    frame. 17 KB and 20 KB files in this corpus are the tell.

  Groups are assigned from the filename prefix, which is how this project has
  named its captures all along (fac_/fv_ = factory, tow_/tower_ = tower,
  home_ = home, park_/wall_/gridtest_ = park, grandpa/threat/eyes_ = character).
  An unmatched prefix is reported as UNKNOWN rather than dumped into a level.
#>
param([int]$ReviewWidth = 760)

$roots = @(
  'E:\GNight\Research\evidence\eyes_gate',
  'E:\GNight\Research\evidence',
  'E:\GNight\Saved\shots'
)
$reviewDir = 'E:\GNight\_staging\review'
New-Item -ItemType Directory -Path $reviewDir -Force | Out-Null

Add-Type -AssemblyName System.Drawing

function Group-Of($name) {
  $n = $name.ToLower()
  switch -Regex ($n) {
    'factory|fac_|fv_|fx|fl[0-9]|rg[0-9a-c]' { return 'Factory' }
    'tower|tow_|tz_|probe_tower|catk'      { return 'Tower' }
    'home|probe_home|hz_'                 { return 'Home' }
    'park|wall|grid|gazebo|carousel|skylight|wind|scale|topdown|gate|mipfix|ground' { return 'Park' }
    'grandpa|threat|pie_threat|runh_threat|eyes_|eye|mat_gn_face|mesh_gn|heal|new_eye|fixed_eye|eyelevel|tightfrustum|isolate' { return 'Character' }
    'gn_|ui_style|calib|loading'           { return 'UI' }
    default                               { return 'UNKNOWN' }
  }
}

$rows = @()
foreach ($r in $roots) {
  foreach ($f in Get-ChildItem (Join-Path $r '*.png') -ErrorAction SilentlyContinue) {
    if ($f.FullName -like "*\_staging\review\*") { continue }
    $grp = Group-Of $f.Name
    $rec = [pscustomobject]@{
      Group = $grp; File = $f.Name; Bytes = $f.Length
      Path = $f.FullName.Replace('E:\GNight\','')
      W = 0; H = 0
      NearBlackPct = -1; FlatPct = -1; AvgR = 0; AvgG = 0; AvgB = 0
      UniqueColors = 0
      Flags = ''
      Review = ''
    }
    try {
      $bmp = [System.Drawing.Bitmap]::FromFile($f.FullName)
      $rec.W = $bmp.Width; $rec.H = $bmp.Height
      $buckets = 0; $hist = @{}; $tot = 0; $sr = 0; $sg = 0; $sb = 0
      for ($y = 0; $y -lt $bmp.Height; $y += 3) {
        for ($x = 0; $x -lt $bmp.Width; $x += 3) {
          $c = $bmp.GetPixel($x, $y)
          $l = [int](0.2126 * $c.R + 0.7152 * $c.G + 0.0722 * $c.B)
          if ($l -lt 2) { $buckets++ }
          $k = ('{0:X2}{1:X2}{2:X2}' -f ($c.R -band 0xF0), ($c.G -band 0xF0), ($c.B -band 0xF0))
          if ($hist.ContainsKey($k)) { $hist[$k]++ } else { $hist[$k] = 1 }
          $tot++; $sr += $c.R; $sg += $c.G; $sb += $c.B
        }
      }
      $bmp.Dispose()
      $rec.NearBlackPct = [Math]::Round(100.0 * $buckets / $tot, 1)
      $top = ($hist.Values | Measure-Object -Maximum).Maximum
      $rec.FlatPct = [Math]::Round(100.0 * $top / $tot, 1)
      $rec.UniqueColors = $hist.Count
      $rec.AvgR = [Math]::Round($sr / $tot); $rec.AvgG = [Math]::Round($sg / $tot); $rec.AvgB = [Math]::Round($sb / $tot)
    } catch {
      $rec.Flags = 'UNREADABLE'
    }

    $flags = @()
    if ($rec.Flags -eq 'UNREADABLE') { $flags += 'UNREADABLE' }
    else {
      if ($rec.NearBlackPct -ge 90) { $flags += "NEAR-BLACK($($rec.NearBlackPct)%)" }
      if ($rec.FlatPct -ge 88)     { $flags += "FLAT($($rec.FlatPct)%)" }
      if ($rec.Bytes -lt 30000)     { $flags += "TINY($($rec.Bytes)B)" }
      if ($rec.UniqueColors -le 6)  { $flags += "FEWCOLORS($($rec.UniqueColors))" }
    }
    $rec.Flags = ($flags -join ' ')
    if ($flags.Count) {
      # downscale so a human/vision reviewer can actually look at it
      try {
        $src = [System.Drawing.Bitmap]::FromFile($f.FullName)
        $w = [Math]::Min($ReviewWidth, $src.Width)
        $h = [int]($src.Height * $w / $src.Width)
        $dst = New-Object System.Drawing.Bitmap $w, $h
        $g = [System.Drawing.Graphics]::FromImage($dst)
        $g.InterpolationMode = 'HighQualityBicubic'
        $g.DrawImage($src, 0, 0, $w, $h)
        $out = Join-Path $reviewDir ("rv_" + $f.BaseName + ".png")
        $dst.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
        $g.Dispose(); $dst.Dispose(); $src.Dispose()
        $rec.Review = $out.Replace('E:\GNight\','')
      } catch {}
    }
    $rows += $rec
  }
}

$csv = 'E:\GNight\_staging\image_sweep.csv'
$rows | Sort-Object Group, File | Export-Csv -Path $csv -NoTypeInformation -Encoding UTF8

Write-Output ("SWEEP: {0} images -> {1}" -f $rows.Count, $csv)
Write-Output ""
Write-Output "=== per group ==="
$rows | Group-Object Group | Sort-Object Name | ForEach-Object {
  $fl = @($_.Group | Where-Object { $_.Flags }).Count
  "  {0,-10} {1,4} images, {2,3} flagged" -f $_.Name, $_.Count, $fl
}
Write-Output ""
Write-Output "=== FLAGGED (these are what a visual reviewer must actually look at) ==="
$rows | Where-Object { $_.Flags } | Sort-Object Group, File | ForEach-Object {
  "  [{0,-9}] {1,-42} {2}" -f $_.Group, $_.File, $_.Flags
}
Write-Output ""
Write-Output "=== worst flat-or-black per group (top 3 each) ==="
foreach ($g in ($rows | Group-Object Group | Sort-Object Name)) {
  $worst = @($g.Group | Sort-Object -Property @{E={ $_.NearBlackPct + $_.FlatPct }} -Descending | Select-Object -First 3)
  if ($worst.Count) {
    "  --- $($g.Name) ---"
    $worst | ForEach-Object {
      "    {0,-40} nb={1,5}%  flat={2,5}%  colors={3,5}  avg=({4},{5},{6})  {7}" -f `
        $_.File, $_.NearBlackPct, $_.FlatPct, $_.UniqueColors, $_.AvgR, $_.AvgG, $_.AvgB, $_.Bytes
    }
  }
}