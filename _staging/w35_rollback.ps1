# W35 apply rollback: restore Content/GN_Character from _staging/backup/w35_pre_apply.
#
# Use ONLY if _staging/build/w35_apply_final.py died after its destructive step 1/2 (which free
# the shipped anim and skeleton paths) and did not reach APPLY_W35_SAVED.
#
# Restores the 10 backed-up .uasset files byte-for-byte and deletes any GN_Grandpa_Build* junk a
# partial run may have left, then re-verifies every restored file against the backup SHA256.json.
param([switch] $DryRun)

$ErrorActionPreference = 'Stop'
$bk     = 'E:\GNight\_staging\backup\w35_pre_apply'
$dest   = 'E:\GNight\Content\GN_Character'
$expect = Get-Content -Raw -LiteralPath (Join-Path $bk 'SHA256.json') | ConvertFrom-Json

Write-Output "=== W35 rollback $(if ($DryRun) {'(DRY RUN)'} else {''}) ==="

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

# 1 remove junk a partial apply may have created
$junk = Get-ChildItem -LiteralPath $dest -Filter 'GN_Grandpa_Build*' -File -ErrorAction SilentlyContinue
if ($junk) {
  foreach ($j in $junk) {
    Write-Output ("  junk  " + $j.Name + " (" + $j.Length + " B)")
    if (-not $DryRun) { Remove-Item -LiteralPath $j.FullName -Force }
  }
} else { Write-Output "  junk  (none)" }

# 2 restore every backed-up asset
$ok = 0; $bad = 0
foreach ($row in $expect) {
  $src = Join-Path $bk ($row.asset + '.uasset')
  if (-not (Test-Path -LiteralPath $src)) { Write-Output ("  MISSING-IN-BACKUP " + $row.asset); $bad++; continue }
  $tgt = Join-Path $dest ($row.asset + '.uasset')
  if (-not $DryRun) { Copy-Item -LiteralPath $src -Destination $tgt -Force }
  $h = (Get-FileHash -LiteralPath $tgt -Algorithm SHA256).Hash
  $match = ($h -eq $row.sha256)
  if ($match) { $ok++ } else { $bad++ }
  Write-Output ("  {0,-34} {1,10} B  {2}" -f $row.asset, (Get-Item -LiteralPath $tgt).Length,
                $(if ($match) { 'OK' } else { 'MISMATCH ' + $h + ' != ' + $row.sha256 }))
}

Write-Output ("=== restored {0} ok, {1} bad ===" -f $ok, $bad)
if ($bad -gt 0) { exit 1 }
