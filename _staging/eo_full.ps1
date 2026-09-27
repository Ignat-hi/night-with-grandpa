param([string]$LevelTag,[string]$Pkg)
. "$PSScriptRoot\eo.ps1"

$acts = (Ue $script:TS_SCENE 'find_actors' @{ name=''; tag=''; collision_channels=@() } | ConvertFrom-Json).returnValue
"PERSISTENT ACTORS: $($acts.Count)"
$rows=@()
foreach ($a in $acts) {
  $rp=$a.refPath; $nm=($rp -split '\.')[-1]
  $cls=((Ue $script:TS_OBJ 'get_class' @{instance=@{refPath=$rp}}) -replace '.*/','' -replace '[^A-Za-z0-9_]','')
  $lab=((Ue $script:TS_ACTOR 'get_label' @{actor=@{refPath=$rp}}) | ConvertFrom-Json).returnValue
  $tr =(Ue $script:TS_ACTOR 'get_actor_transform' @{actor=@{refPath=$rp}} | ConvertFrom-Json).returnValue
  $b  =(Ue $script:TS_ACTOR 'get_actor_bounds' @{actor=@{refPath=$rp}} | ConvertFrom-Json).returnValue
  $mesh=''; $sx=''; $sz=''
  if ($cls -eq 'StaticMeshActor') {
    $j=(Ue $script:TS_OBJ 'get_properties' @{instance=@{refPath=$rp};properties=@('StaticMeshComponent')} | ConvertFrom-Json).returnValue
    $cref=($j | ConvertFrom-Json).StaticMeshComponent.refPath
    if ($cref) {
      $m=(Ue $script:TS_OBJ 'get_properties' @{instance=@{refPath=$cref};properties=@('StaticMesh')} | ConvertFrom-Json).returnValue
      $mesh=($m | ConvertFrom-Json).StaticMesh.refPath
    }
  }
  $rows+=[pscustomobject]@{Name=$nm;Class=$cls;Label=$lab
    X=[math]::Round($tr.location.x,1);Y=[math]::Round($tr.location.y,1);Z=[math]::Round($tr.location.z,1)
    SX=[math]::Round($tr.scale.x,3);SY=[math]::Round($tr.scale.y,3);SZ=[math]::Round($tr.scale.z,3)
    BMin="$($b.min.x),$($b.min.y),$($b.min.z)";BMax="$($b.max.x),$($b.max.y),$($b.max.z)"
    Mesh=($mesh -replace '^/Engine/BasicShapes/','BSc/')}
  $o=$rows[-1]
  "{0,-30} {1,-26} {2,-22} loc=({3,7},{4,7},{5,6}) scl=({6},{7},{8}) mesh={9}" -f $o.Name,$o.Class,$o.Label,$o.X,$o.Y,$o.Z,$o.SX,$o.SY,$o.SZ,$o.Mesh
}
$rows | ConvertTo-Json -Depth 5 | Out-File "E:\GNight\_staging\eo_full_$LevelTag.json" -Encoding utf8
"SAVED eo_full_$LevelTag.json"
