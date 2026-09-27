param([string[]]$Names)
. E:\GNight\_staging\unreal_mcp_lib.ps1
$out = @()
foreach ($n in $Names) {
  $t = Invoke-UE 'EditorToolset.EditorAppToolset' 'SearchCVars' @{ name = $n }
  $out += [pscustomobject]@{ Query = $n; Result = $t }
}
$out | ConvertTo-Json -Depth 10
