# w10_census2.ps1 -- census L_HomeDawn BY CLASS, because find_actors cannot enumerate.
#
# find_actors on this bridge requires name + tag + collision_channels and returns only matches, so
# there is no "give me everything" call. It DOES accept actor_type, so a census by class is
# available and a class is evidence rather than a guess -- which is the point the project's
# find_actors(name=...) trap makes: a label-filtered query fails toward manufacturing work, because
# a null reads as "does not exist". Enumerating by class and reading each actor's OWN name avoids
# that failure mode entirely.
#
# Every class is queried. A class that returns 0 is recorded, because the project's rule is that a
# zero needs a positive control -- the populated classes beside it are that control.
param([string]$Level = '/Game/GrandpaNight/Maps/L_HomeDawn')
$ErrorActionPreference = 'Continue'
. 'E:\GNight\_staging\mcp.ps1'
$SCENE = 'editor_toolset.toolsets.scene.SceneTools'
$ACTOR = 'editor_toolset.toolsets.actor.ActorTools'

if (-not (Connect-Mcp)) { Write-Output 'MCP NOT CONNECTED'; exit 1 }
$want = ($Level -split '/')[-1]
$g = Mcp-Call -Toolset $SCENE -Tool 'get_current_level' -Arguments @{} -Timeout 180
Write-Output "get_current_level -> $g"
if (([string]$g) -notmatch [regex]::Escape($want)) { Write-Output 'MAP MISMATCH - stopping'; exit 1 }
Write-Output "map asserted: $want"
Start-Sleep -Seconds 3

$CLASSES = @(
  '/Script/Engine.StaticMeshActor','/Script/Engine.Brush','/Script/Engine.Volume',
  '/Script/Engine.CineCameraActor','/Script/Engine.PlayerStart','/Script/Engine.Light',
  '/Script/Engine.PointLight','/Script/Engine.SpotLight','/Script/Engine.DirectionalLight',
  '/Script/Engine.SkyLight','/Script/Engine.PostProcessVolume','/Script/Engine.NavMeshBoundsVolume',
  '/Script/Engine.CameraActor','/Script/Engine.TriggerBox','/Script/Engine.SplineActor',
  '/Script/Engine.AudioVolume','/Script/Engine.Blueprint'
)

$out = @{}
foreach ($cl in $CLASSES) {
    $short = ($cl -split '\.')[-1]
    $res = $null
    try {
        $res = Mcp-Call -Toolset $SCENE -Tool 'find_actors' `
              -Arguments @{ name = ''; tag = ''; collision_channels = @(); actor_type = @{ refPath = $cl } } `
              -Timeout 300 -Id 90
    } catch { $res = "EXC " + $_.Exception.Message }
    $s = [string]$res
    if ($s -match 'Unknown tool|input param .* is required') {
        Write-Output ("{0,-26} QUERY-ERR  {1}" -f $short, $s.Substring(0, [Math]::Min(90, $s.Length)))
        continue
    }
    $paths = [regex]::Matches($s, '"path"\s*:\s*"([^"]+)"') | ForEach-Object { $_.Groups[1].Value }
    $out[$short] = $paths
    Write-Output ("{0,-26} {1,4}" -f $short, $paths.Count)
}

Write-Output ""
Write-Output "=== STATIC MESH ACTORS: name -> bounds (cm). This is the SHELL. ==="
$sm = @()
if ($out['StaticMeshActor']) {
  foreach ($p in $out['StaticMeshActor']) {
      $b = $null
      try { $b = Mcp-Call -Toolset $ACTOR -Tool 'get_actor_bounds' -Arguments @{ actor = @{ refPath = $p } } -Timeout 120 -Id 91 } catch {}
      $t = [string]$b
      $mn = [regex]::Match($t, '"min"\s*:\s*\{\s*"x"\s*:\s*(-?[\d.]+)[^}]*?"y"\s*:\s*(-?[\d.]+)[^}]*?"z"\s*:\s*(-?[\d.]+)')
      $mx = [regex]::Match($t, '"max"\s*:\s*\{\s*"x"\s*:\s*(-?[\d.]+)[^}]*?"y"\s*:\s*(-?[\d.]+)[^}]*?"z"\s*:\s*(-?[\d.]+)')
      if ($mn.Success -and $mx.Success) {
          $x0=[double]$mn.Groups[1].Value; $y0=[double]$mn.Groups[2].Value; $z0=[double]$mn.Groups[3].Value
          $x1=[double]$mx.Groups[1].Value; $y1=[double]$mx.Groups[2].Value; $z1=[double]$mx.Groups[3].Value
          $name = ($p -split '\.')[-2]
          $sm += [pscustomobject]@{ Name=$name; Path=$p; X0=$x0; Y0=$y0; Z0=$z0; X1=$x1; Y1=$y1; Z1=$z1
                                    SX=$x1-$x0; SY=$y1-$y0; SZ=$z1-$z0 }
      } else {
          $sm += [pscustomobject]@{ Name=(($p -split '\.')[-2]); Path=$p; X0=$null }
      }
  }
}
Write-Output ("parsed bounds: {0} of {1}" -f ($sm | Where-Object { $_.SX -ne $null }).Count, $sm.Count)
Write-Output ""
Write-Output ("{0,-30} {>10} {>10} {>10} {>10} {>10} {>10} {>8} {>8} {>8}" -f 'name','minX','minY','minZ','maxX','maxY','maxZ','sizeX','sizeY','sizeZ')
$sm | Where-Object { $_.SX -ne $null } | Sort-Object -Property @{Expression={$_.SX*$_.SY*$_.SZ}; Descending=$true} |
    ForEach-Object { Write-Output ("{0,-30} {1,10:N0} {2,10:N0} {3,10:N0} {4,10:N0} {5,10:N0} {6,10:N0} {7,8:N0} {8,8:N0} {9,8:N0}" -f `
        $_.Name,$_.X0,$_.Y0,$_.Z0,$_.X1,$_.Y1,$_.Z1,$_.SX,$_.SY,$_.SZ) }

$sm | Where-Object { $_.SX -ne $null } | ConvertTo-Json -Depth 4 |
    Set-Content -Path 'E:\GNight\_staging\w10_staticmesh_bounds.json' -Encoding UTF8
Write-Output ""
Write-Output "wrote _staging\w10_staticmesh_bounds.json"
