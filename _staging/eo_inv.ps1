param([string]$LevelTag)
. "$PSScriptRoot\eo.ps1"

# Wrap a refPath under a named argument key (get_class wants 'instance', actor tools want 'actor')
function A([string]$key,[string]$p) { return @{ $key = @{ refPath = $p } } }

$acts = (Ue $script:TS_SCENE 'find_actors' @{ name=''; tag=''; collision_channels=@() } | ConvertFrom-Json).returnValue
"PERSISTENT ACTORS: $($acts.Count)"
""
"{0,-32} {1,-30} {2,-24} {3,9} {4,9} {5,9}  {6}" -f 'NAME','CLASS','LABEL','X','Y','Z','MESH'

$out = @()
foreach ($a in $acts) {
  $rp  = $a.refPath
  $nm  = ($rp -split '\.')[-1]
  $cls = ((Ue $script:TS_OBJ 'get_class' (A 'instance' $rp)) -replace '.*/','' -replace '"','')
  $lab = ((Ue $script:TS_ACTOR 'get_label' (A 'actor' $rp)) | ConvertFrom-Json).returnValue
  $tr  = (Ue $script:TS_ACTOR 'get_actor_transform' (A 'actor' $rp) | ConvertFrom-Json).returnValue
  $mesh = ''
  if ($cls -eq 'StaticMeshActorClass') {
    $comp = (Ue $script:TS_OBJ 'get_properties' @{ instance=(A 'instance' $rp).instance; properties=@('StaticMeshComponent') } | ConvertFrom-Json)
    $cref = $comp.returnValue.StaticMeshComponent.refPath
    if ($cref) {
      $mesh = ((Ue $script:TS_OBJ 'get_properties' @{ instance=@{refPath=$cref}; properties=@('StaticMesh') } | ConvertFrom-Json).returnValue.StaticMesh.refPath)
    }
  }
  $out += [pscustomobject]@{ Name=$nm; Class=$cls; Label=$lab
    X=[math]::Round($tr.location.x,1); Y=[math]::Round($tr.location.y,1); Z=[math]::Round($tr.location.z,1)
    Mesh=$mesh }
  $o=$out[-1]
  "{0,-32} {1,-30} {2,-24} {3,9} {4,9} {5,9}  {6}" -f $o.Name,$o.Class,$o.Label,$o.X,$o.Y,$o.Z,($o.Mesh -replace '^/Engine/BasicShapes/','')
}
$out | ConvertTo-Json -Depth 5 | Out-File "E:\GNight\_staging\eo_inv_$LevelTag.json" -Encoding utf8
"SAVED eo_inv_$LevelTag.json"
