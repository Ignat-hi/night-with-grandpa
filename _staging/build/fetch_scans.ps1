#requires -Version 7
<#
  GNight asset fetch - CC0 only, no login, no account, no purchase.
  URLs + expected byte counts verified live 2026-09-27
  (Research\scan_download_verification_2026-09-27.md).

  Differences from the verifier's draft script, all deliberate:
   1. HttpClient (AllowAutoRedirect=$true) instead of Invoke-WebRequest, because
      ambientCG get?file= answers 302 to a per-request-token CDN and we need the
      FINAL status code + final Content-Length, not a PowerShell exception.
   2. Per-file HTTP status, final URI, Content-Type and redirect flag recorded
      into a TSV manifest so the report table is evidence, not assertion.
   3. Destination is grouped by asset FAMILY (the brief asked for that), not flat.
   4. 429/503 back-off: 30s then halve the rate, max 3 attempts (verifier §6).
   5. Never fetches the same path twice: an exact-size hit on disk short-circuits.

  Serial only. ambientCG 1/1500ms, Poly Haven 1/250ms.
#>

$ErrorActionPreference = 'Continue'

$Dest     = 'E:\GNight\_staging\downloads'
$UA       = 'GNightAssetFetcher/1.0 (LO / GNight; contact: local project)'
$SleepA   = 1500    # ms between ambientCG requests
$SleepP   = 250     # ms between Poly Haven requests
$Need     = [int64]221979609     # bytes, verified total
$Margin   = [int64](1024 * 1MB)  # headroom demanded on E:
$LogDir   = 'C:\Users\Ignat\AppData\Local\Temp\opencode'
$Manifest = Join-Path $LogDir 'gn_fetch_manifest.tsv'

New-Item -ItemType Directory -Force -Path $Dest   | Out-Null
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
if (Test-Path $Manifest) { Remove-Item $Manifest -Force }

$free = (Get-PSDrive E).Free
$verdict = if ($free -gt ($Need + $Margin)) { 'OK' } else { 'ABORT - not enough space' }
Write-Host ("FREE {0:N0} B on E: / NEED {1:N0} B / VERDICT {2}" -f $free, $Need, $verdict)
Write-Host ("Manifest -> {0}" -f $Manifest)
if ($free -le ($Need + $Margin)) { throw 'Not enough free space on drive E - aborting before any transfer.' }

# ---- state ----
$script:rows      = [System.Collections.Generic.List[object]]::new()
$script:ok        = 0
$script:cached    = 0
$script:missing   = [System.Collections.Generic.List[string]]::new()   # HTTP 404 etc, non-fatal
$script:failList  = [System.Collections.Generic.List[string]]::new()   # wrong size / hard error
$script:reqs      = 0

# ---- one shared HttpClient, redirects followed (trap #1) ----
$handler = [System.Net.Http.HttpClientHandler]::new()
$handler.AllowAutoRedirect = $true
$handler.MaxAutomaticRedirections = 8
$Client  = [System.Net.Http.HttpClient]::new($handler)
$Client.Timeout = [TimeSpan]::FromSeconds(300)
$Client.DefaultRequestHeaders.Add('User-Agent', $UA)

function Save([string]$url, [string]$rel, [int64]$exp, [string]$hst,
              [string]$family, [string]$asset) {
    $out = Join-Path $Dest $rel
    $rec = [pscustomobject]@{
        family=$family; asset=$asset; host=$hst; rel=$rel; url=$url
        expected=$exp; actual=[int64]0; declared=[int64]0; status=''
        redirected=''; ctype=''; verdict=''; reason=''
    }

    # never fetch the same path twice
    if (Test-Path -LiteralPath $out) {
        $have = (Get-Item -LiteralPath $out).Length
        if ($have -eq $exp) {
            $rec.actual = $have; $rec.status = '200(cached)'; $rec.verdict = 'PASS'
            $rec.reason = 'already on disk, exact size - not re-fetched'
            $script:rows.Add($rec); $script:ok++; $script:cached++
            Write-Host ("  PASS* {0,-62} {1,12:N0}  (cached, not re-fetched)" -f $rel, $have)
            return
        }
        $rec.reason = "pre-existing file is $have B, expected $exp B - re-fetching"
        Write-Host ("  STALE {0,-62} {1,12:N0} != {2:N0}  re-fetching" -f $rel, $have, $exp) -ForegroundColor Yellow
        Remove-Item -LiteralPath $out -Force -EA SilentlyContinue
    }

    $sub = Split-Path $rel -Parent
    if ($sub) { New-Item -ItemType Directory -Force -Path (Join-Path $Dest $sub) | Out-Null }

    $attempt = 0
    while ($true) {
        $attempt++
        try {
            $script:reqs++
            $req  = [System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::Get, $url)
            $resp = $Client.SendAsync($req, [System.Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
            $status    = [int]$resp.StatusCode
            $finalUri  = $resp.RequestMessage.RequestUri.ToString()
            $rec.redirected = if ($finalUri -ne $url) { 'yes' } else { 'no' }
            $rec.ctype  = if ($resp.Content.Headers.ContentType) { $resp.Content.Headers.ContentType.ToString() } else { '' }
            if ($null -ne $resp.Content.Headers.ContentLength) { $rec.declared = $resp.Content.Headers.ContentLength }
            $rec.status = [string]$status

            # ---- throttle handling: back off 30s then halve the rate, max 3 attempts ----
            if ($status -eq 429 -or $status -eq 503) {
                $resp.Dispose()
                if ($attempt -le 3) {
                    $wait = 30 * $attempt
                    Write-Host ("  RATE  {0,-62} HTTP {1} - back off {2}s (attempt {3}/3)" -f $rel,$status,$wait,$attempt) -ForegroundColor Yellow
                    Start-Sleep -Seconds $wait
                    if ($hst -eq 'ambientCG') { $script:SleepA = [int]($script:SleepA * 2) }
                    else { $script:SleepP = [int]($script:SleepP * 2) }
                    continue
                }
                $rec.verdict = 'FAIL'; $rec.reason = "HTTP $status rate-limited, 3 attempts exhausted"
                $script:rows.Add($rec); $script:failList.Add("$rel (HTTP $status rate-limited)")
                Write-Host ("  FAIL  {0,-62} HTTP {1} rate-limited, retries exhausted" -f $rel,$status) -ForegroundColor Red
                return
            }

            # ---- any non-200: log the exact status, skip, keep going ----
            if ($status -ne 200) {
                $resp.Dispose()
                $rec.verdict = 'MISS'; $rec.reason = "HTTP $status"
                $script:rows.Add($rec); $script:missing.Add("$rel (HTTP $status)")
                Write-Host ("  MISS  {0,-62} HTTP {1}  ctype={2}  - continuing" -f $rel,$status,$rec.ctype) -ForegroundColor DarkGray
                return
            }

            # ---- stream to disk ----
            $stream = $resp.Content.ReadAsStreamAsync().GetAwaiter().GetResult()
            $fs = [System.IO.File]::Create($out)
            try { $stream.CopyTo($fs, 1MB) } finally { $fs.Dispose(); $stream.Dispose(); $resp.Dispose() }

            $len = (Get-Item -LiteralPath $out).Length
            $rec.actual = $len
            if ($len -eq $exp) {
                $rec.verdict = 'PASS'
                if ($rec.declared -ne 0 -and $rec.declared -ne $len) {
                    $rec.reason = "declared Content-Length $($rec.declared) != bytes on disk $len"
                }
                $script:rows.Add($rec); $script:ok++
                Write-Host ("  PASS  {0,-62} {1,12:N0}  {2}" -f $rel, $len, $(if($rec.redirected -eq 'yes'){'302->CDN'}else{'direct'}))
            } else {
                $rec.verdict = 'FAIL'
                $rec.reason  = "size on disk $len != expected $exp"
                $script:rows.Add($rec); $script:failList.Add("$rel (size $len != $exp)")
                Write-Host ("  SIZE! {0,-62} {1,12:N0} != {2,12:N0}  TRUNCATED/CORRUPT" -f $rel,$len,$exp) -ForegroundColor Yellow
            }
            Start-Sleep -Milliseconds $(if ($hst -eq 'ambientCG') { $script:SleepA } else { $script:SleepP })
            return
        }
        catch {
            $msg = $_.Exception.Message
            if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out -Force -EA SilentlyContinue }
            if ($attempt -le 2) {
                Write-Host ("  RETRY {0,-62} {1}  (attempt {2}/3)" -f $rel,$msg,$attempt) -ForegroundColor Yellow
                Start-Sleep -Seconds 5
                continue
            }
            $rec.verdict = 'FAIL'; $rec.reason = $msg
            $script:rows.Add($rec); $script:failList.Add("$rel ($msg)")
            Write-Host ("  FAIL  {0,-62} {1}" -f $rel,$msg) -ForegroundColor Red
            return
        }
    }
}

# ---- Poly Haven models: the .gltf URL alone is the MANIFEST only (trap #2) ----
function GetModel([string]$id, [string]$tier) {
    try { $j = Invoke-RestMethod "https://api.polyhaven.com/files/$id" -Headers @{ 'User-Agent' = $UA } -TimeoutSec 30 }
    catch { $script:failList.Add("$id (api: $($_.Exception.Message))"); Write-Host ("  APIFAIL {0} {1}" -f $id,$_.Exception.Message) -ForegroundColor Red; return }
    $g = $j.gltf.'1k'.gltf
    if (-not $g) { $script:failList.Add("$id (no gltf/1k in API)"); return }
    $set = @([pscustomobject]@{ n = "$($id)_1k.gltf"; u = $g.url; s = [int64]$g.size })
    foreach ($p in $g.include.PSObject.Properties) {
        $set += [pscustomobject]@{ n = $p.Name; u = $p.Value.url; s = [int64]$p.Value.size }
    }
    $tot = [int64](($set | Measure-Object s -Sum).Sum)
    Write-Host ("MODEL {0}  tier={1}  files={2}  expect={3:N0} B" -f $id,$tier,$set.Count,$tot) -ForegroundColor DarkCyan
    foreach ($f in $set) { Save $f.u "polyhaven\models\$id\$($f.n)" $f.s 'polyhaven' "polyhaven-model-gltf1k" $id }
}

function GetHdri([string]$id) {
    try { $j = Invoke-RestMethod "https://api.polyhaven.com/files/$id" -Headers @{ 'User-Agent' = $UA } -TimeoutSec 30 }
    catch { $script:failList.Add("$id (api: $($_.Exception.Message))"); return }
    $h = $j.hdri.'1k'.hdr
    if (-not $h) { $script:failList.Add("$id (no hdri/1k hdr in API)"); return }
    Save $h.url "polyhaven\hdri\${id}_1k.hdr" ([int64]$h.size) 'polyhaven' 'polyhaven-hdri-hdr1k' $id
}

# ---- ambientCG: get?file= is a 302 to a tokenised CDN, never hardcode it (trap #1) ----
function GetMat([string]$id, [string]$attr, [int64]$exp, [string]$tier) {
    $fam = if ($attr -eq '1K') { 'ambientcg-hdri-zip1k' } else { 'ambientcg-material-jpg1k' }
    $dir = if ($attr -eq '1K') { 'hdri' } else { 'materials' }
    Save "https://ambientcg.com/get?file=$($id)_$($attr).zip" "ambientcg\$dir\$($id)_$($attr).zip" $exp 'ambientCG' $fam "$id [$tier]"
}

Write-Host "`n=== TIER 1 - PARK GROUND (breaks the 10 m tiling grid) ===" -ForegroundColor Cyan
GetMat 'Asphalt033'        '1K-JPG' 9722569 'T1'
GetMat 'Asphalt031'        '1K-JPG' 8699189 'T1'
GetMat 'PavingStones036'   '1K-JPG' 9354813 'T1'
GetMat 'PavingStones046'   '1K-JPG' 8341959 'T1'
GetMat 'PavingStones151'   '1K-JPG' 8736158 'T1'
GetMat 'Gravel043'         '1K-JPG' 10405844 'T1'
GetMat 'Ground109'         '1K-JPG' 9101131 'T1'

Write-Host "`n=== TIER 2 - PARK PROPS + FENCE + DEAD WOOD ===" -ForegroundColor Cyan
foreach ($m in 'concrete_road_barrier','concrete_road_barrier_02','street_lamp_01','street_lamp_02',
               'painted_wooden_bench','modular_street_seating','modular_chainlink_fence','large_iron_gate',
               'dead_tree_trunk','dry_branches_medium_01','dead_quiver_branch_01','planter_box_01') { GetModel $m 'T2' }

Write-Host "`n=== TIER 3 - FACTORY SHELL ===" -ForegroundColor Cyan
GetMat 'CorrugatedSteel009' '1K-JPG' 3912365 'T3'
GetMat 'MetalWalkway014'    '1K-JPG' 8551448 'T3'
GetMat 'Rust004'            '1K-JPG' 8155677 'T3 (procedural, not a scan)'

Write-Host "`n=== TIER 4 - FACTORY + TOWER MESHES ===" -ForegroundColor Cyan
foreach ($m in 'rollershutter_door','modular_airduct_rectangular_01','modular_airduct_circular_01',
               'modular_industrial_pipes_01','old_military_crate','wooden_crate_01','steel_frame_shelves_01',
               'barrel_03','wooden_ladder','portable_welding_cart','bench_vice_01','utility_box_01') { GetModel $m 'T4' }

Write-Host "`n=== TIER 5 - TOWER + HOME SURFACES ===" -ForegroundColor Cyan
GetMat 'Bricks075A'        '1K-JPG' 5556532 'T5'
GetMat 'Bricks097'         '1K-JPG' 5172084 'T5'
GetMat 'Plaster007'        '1K-JPG' 8071422 'T5'
GetMat 'PaintedPlaster017' '1K-JPG' 4721132 'T5'
GetMat 'Planks021'         '1K-JPG' 7052612 'T5'

Write-Host "`n=== TIER 6 - TOWER + HOME OBJECTS ===" -ForegroundColor Cyan
foreach ($m in 'caged_hanging_light','industrial_caged_sconce','pot_enamel_01','barrel_stove',
               'pull_chain_light_socket','russian_food_cans_01') { GetModel $m 'T6' }

Write-Host "`n=== TIER 7 - ENVIRONMENT / IBL ===" -ForegroundColor Cyan
foreach ($h in 'cobblestone_street_night','kloofendal_overcast','overcast_industrial_courtyard',
               'industrial_workshop_foundry','dresden_station_night','rogland_overcast',
               'rogland_clear_night','urban_alley_01') { GetHdri $h }

Write-Host "`n=== TIER 8 - ambientCG NIGHT HDRI (bracketed panoramas) ===" -ForegroundColor Cyan
GetMat 'NightSkyHDRI001'        '1K' 3687479 'T8'
GetMat 'NightEnvironmentHDRI001' '1K' 3434971 'T8'

# ---- manifest ----
$script:rows | Export-Csv -Path $Manifest -Delimiter "`t" -NoTypeInformation -Encoding utf8

$onDisk = [int64](Get-ChildItem $Dest -Recurse -File | Measure-Object Length -Sum).Sum
$expSum = [int64](($script:rows | Measure-Object expected -Sum).Sum)

Write-Host "`n================ SUMMARY ================"
Write-Host ("Files PASS   : {0}  (of which {1} already on disk, not re-fetched)" -f $script:ok, $script:cached)
Write-Host ("Files MISS   : {0}  {1}" -f $script:missing.Count, ($script:missing -join ' | '))
Write-Host ("Files FAIL   : {0}  {1}" -f $script:failList.Count, ($script:failList -join ' | '))
Write-Host ("HTTP requests issued : {0}" -f $script:reqs)
Write-Host ("Expected (sum of manifest) : {0:N0} B ({1:N1} MB)" -f $expSum, ($expSum/1MB))
Write-Host ("On disk                   : {0:N0} B ({1:N1} MB)" -f $onDisk, ($onDisk/1MB))
Write-Host ("Verifier target           : {0:N0} B ({1:N1} MB)" -f $Need, ($Need/1MB))
Write-Host ("Delta vs target           : {0:N0} B" -f ($onDisk - $Need))
Write-Host ("Free on E: now            : {0:N1} GB" -f ((Get-PSDrive E).Free/1GB))

if ($script:failList.Count -eq 0 -and $script:missing.Count -eq 0 -and $onDisk -eq $Need) {
    Write-Host 'RESULT: COMPLETE - byte-exact against the verifier target.' -ForegroundColor Green
} else {
    Write-Host 'RESULT: INCOMPLETE - see MISS/FAIL above.' -ForegroundColor Red
}
$Client.Dispose()
