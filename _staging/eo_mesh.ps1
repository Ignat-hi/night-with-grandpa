param([string]$LevelTag)
. "$PSScriptRoot\eo.ps1"
$acts = (Ue $script:TS_SCENE 'find_actors' @{ name=''; tag=''; collision_channels=@() } | ConvertFrom-Json).returnValue
$rows=@()
foreach ($a in $acts) {
  $rp=$a.refPath; $nm=($rp -split '\.')[-1]
  $cls=((Ue $script:TS_OBJ 'get_class' @{instance=@{refPath=$rp}}) | ConvertFrom-Json).returnValue.refPath
  $cls=$cls -replace '^.*\.',''
  if ($cls -ne 'StaticMeshActor') { continue }
  $lab=((Ue $script:TS_ACTOR 'get_label' @{actor=@{refPath=$rp}}) | ConvertFrom-Json).returnValue
  $c=(Ue $script:TS_OBJ 'get_properties' @{instance=@{refPath=$rp};properties=@('StaticMeshComponent')} | ConvertFrom-Json).returnValue
  $cref=($c | ConvertFrom-Json).StaticMeshComponent.refPath
  $mesh=''
  if ($cref) {
    $m=(Ue $script:TS_OBJ 'get_properties' @{instance=@{refPath=$cref};properties=@('StaticMesh')} | ConvertFrom-Json).returnValue
    $mesh=(($m | ConvertFrom-Json).StaticMesh.refPath)
  }
  $short=$mesh -replace '^/Engine/BasicShapes/','BSc/' -replace '^/Engine/', 'Eng/'
  $rows+=[pscustomobject]@{Actor=$nm;Label=$lab;Mesh=$mesh}
  "{0,-20} {1,-20} {2}" -f $nm,$lab,$short
}
$rows | ConvertTo-Json -Depth 4 | Out-File "E:\GNight\_staging\eo_meshes_$LevelTag.json" -Encoding utf8
"SM ACTORS: $($rows.Count)"
"GREYBOX (/Engine/BasicShapes): " + (($rows | Where-Object { $_.Mesh -like '/Engine/BasicShapes/*' }).Count)
"SAVED eo_meshes_$LevelTag.json"
