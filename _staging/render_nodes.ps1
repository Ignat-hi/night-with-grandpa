param([string]$InFile, [string]$OutFile)
$j = Get-Content $InFile -Raw -Encoding utf8 | ConvertFrom-Json
$sb = [System.Text.StringBuilder]::new()
function Short([string]$rp) { if(-not $rp){return '-'}; ($rp -split ':')[-1] }

foreach ($n in $j.returnValue) {
  $id = Short $n.node.refPath
  [void]$sb.AppendLine("=== $id  |  $($n.type_id)  |  pos=($($n.position.x),$($n.position.y))")
  foreach ($p in @($n.input_pins)) {
    $cn = @()
    foreach ($c in @($p.connected_pins)) { $cn += "$(Short $c.node.refPath)#$($c.index_id)" }
    $link = if ($cn.Count) { '  <== ' + ($cn -join ' + ') } else { '' }
    $val  = if ($p.value -ne '') { "  = '$($p.value)'" } else { '' }
    [void]$sb.AppendLine("   IN  [$($p.pin_id.index_id)] $($p.name) : $($p.type_id)$val$link")
  }
  foreach ($p in @($n.output_pins)) {
    $cn = @()
    foreach ($c in @($p.connected_pins)) { $cn += "$(Short $c.node.refPath)#$($c.index_id)" }
    $link = if ($cn.Count) { '  ==> ' + ($cn -join ' + ') } else { '  (unconnected)' }
    [void]$sb.AppendLine("   OUT [$($p.pin_id.index_id)] $($p.name) : $($p.type_id)$link")
  }
  [void]$sb.AppendLine("")
}
$sb.ToString() | Out-File -FilePath $OutFile -Encoding utf8
"wrote $OutFile"
