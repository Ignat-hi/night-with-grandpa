# animassets.ps1 - are the four AnimSequences actually bound and non-empty?
# Closes the animation question from the data side: PlayAnimation() is provably being
# invoked (PIE flips AnimationMode AnimationBlueprint -> AnimationSingleNode), so if
# the sequences have a live skeleton and a real frame range, the pose must advance.
. E:\GNight\_staging\unreal_mcp_lib.ps1

$anims = @(
  'GN_Grandpa_Anim_GN_Endo_GN_Walk',
  'GN_Grandpa_Anim_GN_Endo_GN_Idle',
  'GN_Grandpa_Anim_GN_Endo_GN_Grab',
  'GN_Grandpa_Anim_GN_Endo_GN_Charge'
)
foreach ($a in $anims) {
  $p = "/Game/GN_Character/$a.$a"
  $r = Invoke-UE 'editor_toolset.toolsets.object.ObjectTools' 'get_properties' `
        @{ instance = @{ refPath = $p }
           properties = @('Skeleton','SequenceLength','bLoop','NumberOfSampledKeys','RateScale') }
  Write-Output "=== $a ==="
  Write-Output ("   " + ($r -replace '\s+',' '))
}
