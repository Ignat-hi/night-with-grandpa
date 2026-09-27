# seatfix_cdo.ps1 - apply the -96 seat to the Blueprint CDO, compile, save.
# The level instance is already set; the CDO is what every future spawn inherits,
# and it carries the same RelativeLocation.Z = 0 bug.
. E:\GNight\_staging\unreal_mcp_lib.ps1

$CDO = '/Game/GN_Character/BP_Threat.Default__BP_Threat_C:CharacterMesh0'
$BP  = '/Game/GN_Character/BP_Threat'

function Get-RL([string]$ref) {
  $r = Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'get_properties' `
        @{ instance = @{ refPath = $ref }; properties = @('RelativeLocation') }
  if ($r -match '"returnValue":"(.*)"}\s*$') { return ($Matches[1] -replace '\\"','"') }
  return 'UNREADABLE'
}

Write-Output ('CDO before : ' + (Get-RL $CDO))
$r = Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'set_properties' `
      @{ instance = @{ refPath = $CDO }; values = '{"RelativeLocation":{"x":0,"y":0,"z":-96}}' }
Write-Output ('set_properties -> ' + ($r -replace '\s+',' '))
Start-Sleep -Milliseconds 800
Write-Output ('CDO after  : ' + (Get-RL $CDO))

Write-Output ''
Write-Output 'compile_blueprint:'
$c = Invoke-UE 'editor_toolset.toolsets.blueprint.BlueprintTools' 'compile_blueprint' `
      @{ blueprint = @{ refPath = $BP }; warnings_as_errors = $false }
Write-Output ('   ' + ($c -replace '\s+',' '))

Start-Sleep -Seconds 2
Write-Output ''
Write-Output ('CDO re-read after compile : ' + (Get-RL $CDO))

Write-Output ''
Write-Output 'is_dirty:'
foreach ($a in @($BP, '/Game/GrandpaNight/Maps/L_ParkNight')) {
  $d = Invoke-UE 'editor_toolset.toolsets.asset.AssetTools' 'is_dirty' @{ asset_path = $a }
  Write-Output ("   {0,-42} {1}" -f $a, ($d -replace '\s+',' '))
}
