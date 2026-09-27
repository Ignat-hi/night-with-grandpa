# verify.ps1 - post-restart verification that every fix survived to disk.
. E:\GNight\_staging\unreal_mcp_lib.ps1
$ACT  = '/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel.BP_Threat_C_0.CharacterMesh0'
$CDO  = '/Game/GN_Character/BP_Threat.Default__BP_Threat_C:CharacterMesh0'
$SHOTS= 'E:\GNight\Research\shots'

function Get-RL([string]$ref) {
  $r = Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'get_properties' `
        @{ instance = @{ refPath = $ref }; properties = @('RelativeLocation') }
  if ($r -match '"returnValue":"(.*)"}\s*$') { return ($Matches[1] -replace '\\"','"') }
  return 'UNREADABLE'
}

Write-Output '=== 1. mesh seat fix persisted ==='
Write-Output ('   level instance : ' + (Get-RL $ACT))
Write-Output ('   blueprint CDO  : ' + (Get-RL $CDO))

Write-Output ''
Write-Output '=== 2. Lumen cvar (SystemSettings restored to 1) ==='
$c = (Invoke-UE 'EditorToolset.EditorAppToolset' 'SearchCVars' @{ name='r.Lumen.HardwareRayTracing' } | ConvertFrom-Json).returnValue | ConvertFrom-Json
Write-Output ('   r.Lumen.HardwareRayTracing = ' + $c.'r.Lumen.HardwareRayTracing'.value)

Write-Output ''
Write-Output '=== 3. proof frame after a cold restart ==='
$cam = @{ location=@{x=0.0;y=130.0;z=364.0}; rotation=@{pitch=-6.6;yaw=270.0;roll=0}; scale=@{x=1;y=1;z=1} }
$raw = Invoke-UE 'EditorToolset.EditorAppToolset' 'CaptureViewport' `
  @{ captureTransform = $cam; annotations = @{ gridSpacing=0; gridExtent=0; gridHeight=0; classFilter=$null } }
$inner = ($raw | ConvertFrom-Json).returnValue
if ($inner -is [string]) { $inner = $inner | ConvertFrom-Json }
$out = "$SHOTS\W1_PROOF_after_restart.png"
[IO.File]::WriteAllBytes($out, [Convert]::FromBase64String($inner.image.data))
Write-Output ("   wrote $out")

Write-Output ''
Write-Output '=== 4. assets clean ==='
foreach ($a in @('/Game/GN_Character/BP_Threat','/Game/GrandpaNight/Maps/L_ParkNight')) {
  $d = Invoke-UE 'editor_toolset.toolsets.asset.AssetTools' 'is_dirty' @{ asset_path = $a }
  Write-Output ("   {0,-42} {1}" -f $a, ($d -replace '\s+',' '))
}
Write-Output ("   PIE running: " + ((Invoke-UE 'EditorToolset.EditorAppToolset' 'IsPIERunning' @{} | ConvertFrom-Json).returnValue))
