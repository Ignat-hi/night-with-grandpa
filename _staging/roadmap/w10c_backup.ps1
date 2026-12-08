# w10c_backup.ps1 -- unitsfix_editor_runbook.md §4.1 backup block.
# Byte backups + SHA256 manifest BEFORE the first import (§1.6: not optional; the
# working tree carries the uncommitted E1 cloak repair).
# Hashing uses Get-FileHash with a .NET fallback, so a missing cmdlet cannot turn
# the manifest into an empty file that "looks" like it ran.
$ErrorActionPreference = 'Stop'

function Get-Sha256([string]$path) {
    try { return (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash }
    catch {
        $sha = [System.Security.Cryptography.SHA256]::Create()
        $fs = [System.IO.File]::OpenRead($path)
        try { return ([BitConverter]::ToString($sha.ComputeHash($fs))).Replace('-', '') }
        finally { $fs.Close(); $sha.Dispose() }
    }
}

$bk = 'E:\GNight\_staging\backup\unitsfix_2026-12-07'
New-Item -ItemType Directory -Force -Path $bk | Out-Null
$files = @(
    'Content\GN_Character\GN_Grandpa_v43.uasset',
    'Content\GN_Character\GN_Grandpa_Skeleton.uasset',
    'Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Charge.uasset',
    'Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Grab.uasset',
    'Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Idle.uasset',
    'Content\GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Walk.uasset',
    'Content\GN_Character\CA_GN_Cloak.uasset',
    'Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset'
)
$rows = @()
foreach ($f in $files) {
    $src = Join-Path 'E:\GNight' $f
    if (-not (Test-Path -LiteralPath $src)) { Write-Output "MISSING SOURCE: $f"; exit 2 }
    $leaf = Split-Path $f -Leaf
    Copy-Item -LiteralPath $src (Join-Path $bk $leaf) -Force
    $bytes = (Get-Item -LiteralPath $src).Length
    $hash = Get-Sha256 $src
    $rows += [pscustomobject]@{ File = $f; Bytes = $bytes; Hash = $hash }
    Write-Output ("{0}  {1}  {2}" -f $hash, $bytes, $f)
}
$rows | Export-Csv (Join-Path $bk 'manifest_before.csv') -NoTypeInformation
Write-Output ("MANIFEST " + (Join-Path $bk 'manifest_before.csv') + " rows=" + $rows.Count)
# The copy is only a backup if the bytes match: re-hash the copies, not the sources.
$bad = 0
foreach ($r in $rows) {
    $cp = Join-Path $bk (Split-Path $r.File -Leaf)
    $h = Get-Sha256 $cp
    if ($h -ne $r.Hash) { Write-Output ("COPY MISMATCH " + $cp); $bad++ }
}
Write-Output ("COPY VERIFY bad=" + $bad)
if ($bad -ne 0) { exit 3 }
exit 0
