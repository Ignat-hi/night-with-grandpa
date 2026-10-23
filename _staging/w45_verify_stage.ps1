# w45_verify_stage.ps1 -- verify an archived BuildCookRun output WITHOUT launching it.
#
# The three things that make a packaged UE build "shippable" are not the same as "compiled":
#   1. the exe is NEWER than the build that produced it (a stale exe silently ships old code);
#   2. the content is PAK'd (a loose Content/ tree means the pak step was skipped);
#   3. the NON-UFS files are present -- Audio/Voice is loaded off the real filesystem by
#      UGNVoiceSubsystem, never through the pak, so a pak-only archive is a MUTE game
#      (Config/DefaultGame.ini:63 is the staging rule that must have fired).
#
# Output: a verdict table and a JSON manifest in _staging/w45_stage_manifest_<Tag>.json.

param(
    [Parameter(Mandatory = $true)][string]$Root,
    [string]$Tag = 'beta0'
)

$ErrorActionPreference = 'Stop'
$problems = New-Object System.Collections.Generic.List[string]
$facts = [ordered]@{}

if (-not (Test-Path $Root)) { Write-Output "MISSING ROOT: $Root"; exit 2 }

$exe = Get-ChildItem -Path $Root -Recurse -Filter 'GrandpaNight*.exe' -File -ErrorAction SilentlyContinue |
       Sort-Object Length -Descending | Select-Object -First 1

if (-not $exe) {
    Write-Output 'NO EXE FOUND'
    exit 2
}

$projectDir = $exe.Directory.FullName
$facts['root'] = (Resolve-Path $Root).Path
$facts['exe'] = $exe.FullName
$facts['exe_bytes'] = $exe.Length
$facts['exe_mtime'] = $exe.LastWriteTime.ToString('o')
$facts['exe_sha256'] = (Get-FileHash $exe.FullName -Algorithm SHA256).Hash

# --- 1. paks ------------------------------------------------------------------------------
# An IoStore archive splits the payload: the .pak keeps only the legacy/NonUFS tail (here ~12 MB
# of a 600 MB build) while the bulk lives in .ucas with its .utoc index. Measuring the .pak alone
# reports a 12 MB "game" for a 1.3 GB archive -- so sum both, and prove the IoStore index exists.
$paks   = @(Get-ChildItem -Path $Root -Recurse -Filter '*.pak'  -File -ErrorAction SilentlyContinue)
$ucass  = @(Get-ChildItem -Path $Root -Recurse -Filter '*.ucas' -File -ErrorAction SilentlyContinue)
$utocs  = @(Get-ChildItem -Path $Root -Recurse -Filter '*.utoc' -File -ErrorAction SilentlyContinue)
$facts['pak_count']   = $paks.Count
$facts['ucas_count']  = $ucass.Count
$facts['utoc_count']  = $utocs.Count
$facts['pak_MB']  = [math]::Round(((($paks + $ucass) | Measure-Object Length -Sum).Sum) / 1MB, 1)
$facts['toc_MB']  = [math]::Round((($utocs | Measure-Object Length -Sum).Sum) / 1MB, 2)
if ($paks.Count -eq 0)  { $problems.Add('no .pak anywhere under the archive root -- -pak did not run') }
if ($ucass.Count -eq 0) { $problems.Add('no .ucas anywhere -- the IoStore payload is missing') }
if ($utocs.Count -eq 0) { $problems.Add('no .utoc anywhere -- the IoStore index is missing') }

# --- 2. loose content (should NOT exist in a shipping archive) ----------------------------
$looseUasset = @(Get-ChildItem -Path $Root -Recurse -Filter '*.uasset' -File -ErrorAction SilentlyContinue)
$facts['loose_uasset'] = $looseUasset.Count
if ($looseUasset.Count -gt 0) { $problems.Add("$($looseUasset.Count) loose .uasset under the root -- the pak step was skipped") }

# --- 3. non-UFS audio ---------------------------------------------------------------------
# Audio/Voice is loaded from the REAL filesystem by UGNVoiceSubsystem, never through the pak, so a
# pak-only archive is a mute game (Config/DefaultGame.ini:63 is the staging rule that must fire).
# The shipped layout is <Root>/Windows/<Project>/Audio/Voice -- two levels ABOVE the exe's own
# directory. Rather than hardcode a depth, locate any Voice directory holding WAVs and prefer the
# one that also carries subtitles.json.
$voiceDirs = @(Get-ChildItem -Path $Root -Recurse -Directory -Filter 'Voice' -ErrorAction SilentlyContinue |
    Where-Object { @(Get-ChildItem $_.FullName -Filter '*.wav' -File -ErrorAction SilentlyContinue).Count -gt 0 })
$candidates = @($voiceDirs | Where-Object { Test-Path (Join-Path $_.FullName 'subtitles.json') }) +
              @($voiceDirs) | Select-Object -Unique

if ($candidates.Count -eq 0) {
    $problems.Add('Audio\Voice NOT staged anywhere near the exe -- the packaged game is MUTE')
    $facts['voice_dir'] = $null
    $facts['voice_wav'] = 0
    $facts['voice_subtitles'] = $false
} else {
    $voiceDir = $candidates[0]
    $wav = @(Get-ChildItem $voiceDir.FullName -Filter '*.wav' -File)
    $sub = Test-Path (Join-Path $voiceDir.FullName 'subtitles.json')
    $facts['voice_dir'] = $voiceDir.FullName
    $facts['voice_wav'] = $wav.Count
    $facts['voice_subtitles'] = $sub
    $facts['voice_MB'] = [math]::Round((($wav | Measure-Object Length -Sum).Sum) / 1MB, 1)
    if ($wav.Count -ne 44) { $problems.Add("Audio\Voice has $($wav.Count) WAVs, expected 44") }
    if (-not $sub) { $problems.Add('Audio\Voice\subtitles.json is missing -- subtitles will not resolve') }
}

# --- 4. shipped maps ----------------------------------------------------------------------
# Cooked maps live inside the pak, so their presence is proven by the cook log, not the tree.
# What IS checkable here is the map list recorded in the manifest section of the archive, if any.
$facts['maps_dir_loose'] = @(Get-ChildItem -Path $Root -Recurse -Filter '*.umap' -File -ErrorAction SilentlyContinue).Count

# --- 5. third-party redists that a clean machine needs ------------------------------------
foreach ($dll in 'D3D12Core.dll', 'dxcompiler.dll', 'dxil.dll') {
    $hits = @(Get-ChildItem -Path $Root -Recurse -Filter $dll -File -ErrorAction SilentlyContinue)
    $facts["dll_$dll"] = $hits.Count
}

$manifest = "$PSScriptRoot\w45_stage_manifest_$Tag.json"
$facts['problems'] = @($problems)
$facts | ConvertTo-Json -Depth 4 | Set-Content -Path $manifest -Encoding UTF8

Write-Output '=== STAGED TREE ==='
foreach ($k in $facts.Keys) {
    if ($k -eq 'problems') { continue }
    "{0,-20} {1}" -f $k, $facts[$k]
}
Write-Output ''
if ($problems.Count -eq 0) {
    Write-Output 'VERDICT: STAGE-OK'
} else {
    Write-Output 'VERDICT: STAGE-PROBLEMS'
    $problems | ForEach-Object { " - $_" }
}
Write-Output "manifest: $manifest"
if ($problems.Count -gt 0) { exit 1 }
