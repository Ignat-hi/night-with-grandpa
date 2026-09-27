# Scan Download Verification — 2026-09-27

**Lane:** web-verification of the download batch. **Redone from scratch** after a prior connection-error failure.
**Subject:** every URL in `Research/scan_props_shortlist_2026-09-27.md` §1 (25-row table) and §5 (7-batch plan).
**Purpose:** the download batch must not fail halfway. Main thread is about to run it.

**Read-only on the local machine except this one file.** HTTP `HEAD` requests only, plus small JSON API `GET`s.
**No asset body was downloaded. No account created. No purchase. Unreal Editor and MCP :8000 never contacted.**
No proxy was needed — every request in this run went out direct. (`:4444` was available but unnecessary; see §2.)

---

## 0. HEADLINE — five things main thread must know before running anything

1. **`get?file=` is NOT a 200. It is a `302` to a tokenised CDN.** Every ambientCG URL answers **`302 Found`**, with
   `Location: https://acg-download.struffelproductions.com/file/ambientCG-Web/download/<ID>_<8-char-token>/<file>`.
   The token is **regenerated per request** (`Asphalt033` gave `zXa7oWbD` on one call). Consequences: (a) never
   hardcode a CDN URL — it is single-use; (b) your downloader **must follow redirects**; (c) `Invoke-WebRequest`
   follows by default so `-MaximumRedirection 0` will make it *throw*, not report the 302 (this cost the previous
   run its status codes). Following the redirect gives a clean **`200`, `application/zip`, exact `Content-Length`** —
   verified 17/17 this run, byte-identical to the API `size` field.

2. **Poly Haven is dead simple: 30 models + 8 HDRIs, all 200, all byte-exact, zero redirects.** But the §5 URLs
   point at the **`.gltf` manifest only** (2.6 KB–41.8 KB), which is *not* the asset. Each model is 5–14 files
   (manifest + `.bin` + N× JPG). **Downloading the §5 URL alone gives you a broken mesh.** The exact include set
   must come from `api.polyhaven.com/files/<id>`. Also: **the `.bin` is served from the `8k` folder even for the 1k
   tier** (`.../Models/gltf/8k/<id>/<id>.bin`, same md5 at every tier) — another way to guess wrong.

3. **Every one of the 15 ambientCG materials in this plan has a `1K-PNG` tier.** The prior conclusion "ambientCG
   does not offer PNG for every material" is **true only of 28 of 2 011 materials (1.4 %)** and **false for this
   set**. Full numbers in §4. Practical upshot: the plan's "never a `*-PNG*` URL" rule stands, but as a
   *disk/VRAM* choice, not as a *404-avoidance* rule.

4. **No rate limiting exists on either host at these volumes.** 104 requests this run, **zero `429`, zero connection
   resets, zero timeouts**. ambientCG's effective ceiling is its own ~300 ms server latency (≈2–3 req/s, not a
   throttle). Poly Haven sustained **5.7 req/s** at ~40 ms TTFB. Recommended ceiling in §6.

5. **Verified total for what §5 actually enumerates: `221 979 609 B` = 211.7 MB.** The doc's own §5 footer claims
   **≈273.7 MB** and counts *19 materials* and *36 models* — but its batches 1/3/5 list only **15** materials and
   batches 2/4/6 only **30** models. The doc's footer is internally inconsistent with its own batches. Main thread
   should plan on **211.7 MB**, not 273.7 MB. §7 has the 4 optional extras that would close part of the gap.

---

## 1. Reproducible command forms

Three forms were used. All are direct-connect, no proxy.

**(A) ambientCG — raw status + redirect target.** `Invoke-WebRequest -MaximumRedirection 0` **cannot** be used here:
ambientCG answers `302`, and PowerShell turns "redirect with no auto-follow" into an exception
(*"Operation is not valid due to the current state of the object"*), so `$r.StatusCode` is never populated. The
prior run's `-MaximumRedirection`-style probing is why its ambientCG status column is unusable. Use raw `HttpClient`:

```powershell
$h = [System.Net.Http.HttpClientHandler]::new(); $h.AllowAutoRedirect = $false
$c = [System.Net.Http.HttpClient]::new($h); $c.Timeout = [TimeSpan]::FromSeconds(25)
$c.DefaultRequestHeaders.Add('User-Agent','GNightAssetFetcher/1.0')
$r = $c.Send([System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::Head,
      'https://ambientcg.com/get?file=Asphalt033_1K-JPG.zip'))
[int]$r.StatusCode                                  # -> 302
$loc = $r.Headers.Location.ToString()               # -> tokenised CDN URL
$r.Dispose()
$c2 = $c.Send([System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::Head, $loc))
[int]$c2.StatusCode                                 # -> 200
$c2.Content.Headers.ContentLength                   # -> 9722569
```

**(B) Poly Haven — plain `Invoke-WebRequest` works, no redirect handling needed.**

```powershell
Invoke-WebRequest -Method Head -Uri `
  'https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/street_lamp_01/street_lamp_01_1k.gltf' `
  -TimeoutSec 25 -UseBasicParsing
# -> 200, Content-Type model/gltf+json, Content-Length 6419
```

**(C) Byte manifests (this is what makes the script exact — not HEAD).**

```powershell
Invoke-RestMethod 'https://ambientcg.com/api/v3/assets?id=<ID>&include=id,technique,downloads'
Invoke-RestMethod 'https://api.polyhaven.com/files/<ID>' -Headers @{ 'User-Agent'='GNightAssetFetcher/1.0' }
```

Full-catalogue ambientCG sweep (2 011 materials in 5 calls), used for §4:

```powershell
foreach ($off in 0,500,1000,1500,2000) {
  (Invoke-RestMethod "https://ambientcg.com/api/v3/assets?type=material&include=id,title,technique,downloads&limit=500&offset=$off").assets
  Start-Sleep -Milliseconds 1200
}
```

---

## 2. STATUS TABLE — ambientCG, 17 URLs (15 materials + 2 HDRIs)

All 17: front door `302` → CDN `200 application/zip` → exact `Content-Length` == API `size`. **REDIRECTED-OK.**

| # | Asset | URL | Front | CDN | Content-Type | Bytes (CDN) | Bytes (API) | Agree | Class |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `Asphalt033` 1K-JPG | `…/get?file=Asphalt033_1K-JPG.zip` | 302 | **200** | `application/zip` | 9 722 569 | 9 722 569 | ✅ | REDIRECTED-OK |
| 2 | `Asphalt031` 1K-JPG | `…/get?file=Asphalt031_1K-JPG.zip` | 302 | **200** | `application/zip` | 8 699 189 | 8 699 189 | ✅ | REDIRECTED-OK |
| 3 | `PavingStones036` 1K-JPG | `…/get?file=PavingStones036_1K-JPG.zip` | 302 | **200** | `application/zip` | 9 354 813 | 9 354 813 | ✅ | REDIRECTED-OK |
| 4 | `PavingStones046` 1K-JPG | `…/get?file=PavingStones046_1K-JPG.zip` | 302 | **200** | `application/zip` | 8 341 959 | 8 341 959 | ✅ | REDIRECTED-OK |
| 5 | `PavingStones151` 1K-JPG | `…/get?file=PavingStones151_1K-JPG.zip` | 302 | **200** | `application/zip` | **8 736 158** | **8 736 158** | ✅ | REDIRECTED-OK |
| 6 | `Gravel043` 1K-JPG | `…/get?file=Gravel043_1K-JPG.zip` | 302 | **200** | `application/zip` | 10 405 844 | 10 405 844 | ✅ | REDIRECTED-OK |
| 7 | `Ground109` 1K-JPG | `…/get?file=Ground109_1K-JPG.zip` | 302 | **200** | `application/zip` | 9 101 131 | 9 101 131 | ✅ | REDIRECTED-OK |
| 8 | `CorrugatedSteel009` 1K-JPG | `…/get?file=CorrugatedSteel009_1K-JPG.zip` | 302 | **200** | `application/zip` | 3 912 365 | 3 912 365 | ✅ | REDIRECTED-OK |
| 9 | `MetalWalkway014` 1K-JPG | `…/get?file=MetalWalkway014_1K-JPG.zip` | 302 | **200** | `application/zip` | 8 551 448 | 8 551 448 | ✅ | REDIRECTED-OK |
| 10 | `Rust004` 1K-JPG | `…/get?file=Rust004_1K-JPG.zip` | 302 | **200** | `application/zip` | 8 155 677 | 8 155 677 | ✅ | REDIRECTED-OK |
| 11 | `Bricks075A` 1K-JPG | `…/get?file=Bricks075A_1K-JPG.zip` | 302 | **200** | `application/zip` | 5 556 532 | 5 556 532 | ✅ | REDIRECTED-OK |
| 12 | `Bricks097` 1K-JPG | `…/get?file=Bricks097_1K-JPG.zip` | 302 | **200** | `application/zip` | 5 172 084 | 5 172 084 | ✅ | REDIRECTED-OK |
| 13 | `Plaster007` 1K-JPG | `…/get?file=Plaster007_1K-JPG.zip` | 302 | **200** | `application/zip` | 8 071 422 | 8 071 422 | ✅ | REDIRECTED-OK |
| 14 | `PaintedPlaster017` 1K-JPG | `…/get?file=PaintedPlaster017_1K-JPG.zip` | 302 | **200** | `application/zip` | 4 721 132 | 4 721 132 | ✅ | REDIRECTED-OK |
| 15 | `Planks021` 1K-JPG | `…/get?file=Planks021_1K-JPG.zip` | 302 | **200** | `application/zip` | 7 052 612 | 7 052 612 | ✅ | REDIRECTED-OK |
| 16 | `NightSkyHDRI001` 1K | `…/get?file=NightSkyHDRI001_1K.zip` | 302 | **200** | `application/zip` | 3 687 479 | 3 687 479 | ✅ | REDIRECTED-OK |
| 17 | `NightEnvironmentHDRI001` 1K | `…/get?file=NightEnvironmentHDRI001_1K.zip` | 302 | **200** | `application/zip` | 3 434 971 | 3 434 971 | ✅ | REDIRECTED-OK |

**Subtotal: 17/17 OK · 122 677 385 B (116.9 MB).** 14 photogrammetry + 2 HDRI + 1 procedural (`Rust004`).
`PavingStones151` was `UNVERIFIED` ("read from API") in the source doc — **now measured, 8 736 158 B.**

---

## 3. STATUS TABLE — Poly Haven, 38 URLs (30 models + 8 HDRIs)

All 38: **`200` on the first hop. Zero redirects, zero failures.** `dl.polyhaven.org` needs no special handling.

### 3.1 Models — the §5 URL is the **manifest only**; real asset = manifest + include set

`manifest B` is the `Content-Length` of the §5 `.gltf` URL (verified by HEAD). `total B` is the **full gltf/1k asset**
(manifest + `.bin` + N× JPG) from `api.polyhaven.com/files/<id>`. **All 30 totals match the source doc exactly.**

| # | Model | §5 manifest URL HEAD | manifest B | files | **total B** | doc says | agree | Class |
|---|---|---|---|---|---|---|---|---|
| 1 | `concrete_road_barrier` | 200 | 2 868 | 5 | **3 750 787** | 3 750 787 | ✅ | OK |
| 2 | `concrete_road_barrier_02` | 200 | 2 910 | 5 | **2 928 100** | 2 928 100 | ✅ | OK |
| 3 | `street_lamp_01` | 200 | 6 419 | 5 | **2 166 163** | 2 166 163 | ✅ | OK |
| 4 | `street_lamp_02` | 200 | 6 429 | 5 | **1 870 246** | 1 870 246 | ✅ | OK |
| 5 | `painted_wooden_bench` | 200 | 2 835 | 5 | **1 989 639** | 1 989 639 | ✅ | OK |
| 6 | `modular_street_seating` | 200 | 29 629 | **14** | **7 617 972** | 7 617 972 | ✅ | OK |
| 7 | `modular_chainlink_fence` | 200 | 41 838 | 8 | **7 292 015** | 7 292 015 | ✅ | OK |
| 8 | `large_iron_gate` | 200 | 7 101 | 5 | **3 128 181** | 3 128 181 | ✅ | OK |
| 9 | `dead_tree_trunk` | 200 | 2 812 | 5 | **4 787 539** | 4 787 539 | ✅ | OK |
| 10 | `dry_branches_medium_01` | 200 | 5 844 | 5 | **3 251 642** | 3 251 642 | ✅ | OK |
| 11 | `dead_quiver_branch_01` | 200 | 2 866 | 5 | **2 705 203** | 2 705 203 | ✅ | OK |
| 12 | `planter_box_01` | 200 | 2 787 | 5 | **2 339 417** | 2 339 417 | ✅ | OK |
| 13 | `rollershutter_door` | 200 | 5 378 | 6 | **2 342 983** | 2 342 983 | ✅ | OK |
| 14 | `modular_airduct_rectangular_01` | 200 | 37 157 | 8 | **2 766 753** | 2 766 753 | ✅ | OK |
| 15 | `modular_airduct_circular_01` | 200 | 26 467 | 5 | **1 991 846** | 1 991 846 | ✅ | OK |
| 16 | `modular_industrial_pipes_01` | 200 | 15 014 | 8 | **4 823 938** | 4 823 938 | ✅ | OK |
| 17 | `old_military_crate` | 200 | 10 126 | 5 | **2 495 423** | 2 495 423 | ✅ | OK |
| 18 | `wooden_crate_01` | 200 | 5 612 | 5 | **2 277 087** | 2 277 087 | ✅ | OK |
| 19 | `steel_frame_shelves_01` | 200 | 2 766 | 5 | **1 597 356** | 1 597 356 | ✅ | OK |
| 20 | `barrel_03` | 200 | 2 638 | 5 | **574 136** | 574 136 | ✅ | OK |
| 21 | `wooden_ladder` | 200 | 4 390 | 5 | **2 593 249** | 2 593 249 | ✅ | OK |
| 22 | `portable_welding_cart` | 200 | 4 797 | 5 | **2 800 696** | 2 800 696 | ✅ | OK |
| 23 | `bench_vice_01` | 200 | 13 222 | 5 | **2 439 636** | 2 439 636 | ✅ | OK |
| 24 | `utility_box_01` | 200 | 2 766 | 5 | **1 977 061** | *"size from API"* | ✅ **new** | OK |
| 25 | `caged_hanging_light` | 200 | 3 098 | 6 | **3 066 504** | 3 066 504 | ✅ | OK |
| 26 | `industrial_caged_sconce` | 200 | 18 429 | 6 | **3 125 535** | 3 125 535 | ✅ | OK |
| 27 | `pot_enamel_01` | 200 | 4 018 | 5 | **1 744 727** | 1 744 727 | ✅ | OK |
| 28 | `barrel_stove` | 200 | 2 747 | 5 | **2 146 911** | 2 146 911 | ✅ | OK |
| 29 | `pull_chain_light_socket` | 200 | 4 348 | 5 | **2 048 497** | 2 048 497 | ✅ | OK |
| 30 | `russian_food_cans_01` | 200 | 5 587 | 5 | **1 501 900** | 1 501 900 | ✅ | OK |

**Subtotal: 30/30 OK · 171 files · 86 141 142 B (82.2 MB).**
`utility_box_01` was `"size from API"` in §5 Batch 4 — **now measured: 1 977 061 B.**

**Include-URL spot check (15 model files HEADed directly, all 200):** `street_lamp_01` ×5, `painted_wooden_bench` ×5,
`barrel_03` ×5 — manifest, `.bin`, `diff`, `arm`, `nor_gl`. The include set is real and anonymously served.

### 3.2 HDRIs — direct `.hdr`, no redirect, exact

| # | HDRI | URL | Status | Bytes | doc says | agree | Class |
|---|---|---|---|---|---|---|---|
| 31 | `cobblestone_street_night` | `…/HDRIs/hdr/1k/cobblestone_street_night_1k.hdr` | 200 | 1 760 191 | 1 760 191 | ✅ | OK |
| 32 | `kloofendal_overcast` | `…/1k/kloofendal_overcast_1k.hdr` | 200 | 1 590 386 | 1 590 386 | ✅ | OK |
| 33 | `overcast_industrial_courtyard` | `…/1k/overcast_industrial_courtyard_1k.hdr` | 200 | 1 492 745 | 1 492 745 | ✅ | OK |
| 34 | `industrial_workshop_foundry` | `…/1k/industrial_workshop_foundry_1k.hdr` | 200 | 1 701 301 | 1 701 301 | ✅ | OK |
| 35 | `dresden_station_night` | `…/1k/dresden_station_night_1k.hdr` | 200 | 1 744 020 | 1 744 020 | ✅ | OK |
| 36 | `rogland_overcast` | `…/1k/rogland_overcast_1k.hdr` | 200 | 1 469 750 | 1 469 750 | ✅ | OK |
| 37 | `rogland_clear_night` | `…/1k/rogland_clear_night_1k.hdr` | 200 | 1 694 136 | 1 694 136 | ✅ | OK |
| 38 | `urban_alley_01` | `…/1k/urban_alley_01_1k.hdr` | 200 | 1 708 553 | 1 708 553 | ✅ | OK |

**Subtotal: 8/8 OK · 13 161 082 B (12.6 MB).**

### 3.3 Totals

| Group | Count | Bytes | MB |
|---|---|---|---|
| ambientCG materials @ 1K-JPG | 15 | 115 554 935 | 110.2 |
| ambientCG HDRI @ 1K ZIP | 2 | 7 122 450 | 6.8 |
| Poly Haven models @ glTF 1K | 30 (171 files) | 86 141 142 | 82.2 |
| Poly Haven HDRI @ 1K `.hdr` | 8 | 13 161 082 | 12.6 |
| **TOTAL** | **55 URLs / 188 files** | **221 979 609** | **211.7** |

### 3.4 Rows with a malformed or absent URL — stated explicitly, not skipped

- **None malformed.** All 25 §1 rows and all 7 §5 batches map to real, resolving URLs.
- **`§5 Batch 1` row 5** gave `PavingStones151` as *"(read from API)"* with no byte figure. **Resolved: 8 736 158 B.**
- **`§5 Batch 4`** ended with `utility_box_01 ("size from API")`. **Resolved: 1 977 061 B.**
- **`§5 Batch 7`** lists 8 HDRIs but its header says "ENVIRONMENT / IBL. 1K HDR. 23 478 399 B". Measured 8× 1k `.hdr`
  = **13 161 082 B**. The 23 478 399 figure is wrong for 1K (it is closer to a 1K `hdr`+`exr` mix — measured
  `hdr`+`exr` for those 8 = 52 778 704 B). **Use 13 161 082 B.**
- **`§5 Batch 2` and `Batch 4` and `Batch 6` headers** say "≈ 20.0 MB", "≈ 22.6 MB", "≈ 9.3 MB". Measured:
  **43 826 904 B (41.8 MB)**, **28 680 164 B (27.4 MB)**, **13 634 074 B (13.0 MB)**. The doc's per-batch estimates
  are under-counted; the per-asset byte figures in it are all correct. (43 826 904 + 28 680 164 + 13 634 074 =
  86 141 142 = the measured Poly Haven model total, so the three batches are internally consistent.)
- **No URL in §1 or §5 returned 403, 404, TIMEOUT or UNKNOWN.**

---

## 4. PNG tiers — the prior 404 story, re-verified from the live API

The prior run hit two 404s and concluded *"never guess filenames — read the tier list."* Re-tested, both 404s
reproduce, but the generalisation drawn from them was **too broad**.

**Documented API shape** — `https://docs.ambientcg.com/api/v3/assets/`, fetched this run, verbatim:
> "This endpoint delivers metadata and downloadable files for all assets in a JSON-format. The output can be
> filtered using HTTP GET parameters."
> `include` — "Controls what data should be returned. type releaseDate shortDescription longDescription title url
> tags colors dimensions downloadStatistics maps technique downloads relations collections previews thumbnails"
> `technique` allowed values include `surface-photogrammetry` … `surface-procedural-bitmap-elements`.

**404 probes, re-run this run:**

| Probe URL | Status | Reading |
|---|---|---|
| `Asphalt002_1K-PNG.zip` | **404** | `Asphalt002` genuinely has no PNG tier — **reproduces** |
| `Asphalt033_1K-PNG.zip` | **302** (→ 200) | `Asphalt033` **does** have a PNG tier |
| `Asphalt002_1K-JPG.zip` | **302** (→ 200) | `Asphalt002` has JPG — so the 404 is PNG-specific |
| `NightSkyHDRI001_1K-HDR.hdr` | **404** | HDRI archives carry **no format suffix** — **reproduces** |
| `NightSkyHDRI001_1K.zip` | **302** (→ 200) | correct HDRI form |
| `ThisAssetDoesNotExist999_1K-JPG.zip` | **404** | non-existent ID also 404s (same status, different cause) |

**Full-catalogue measurement — all 2 011 materials, 5 API calls this run:**

| Metric | Count | % |
|---|---|---|
| materials total | 2 011 | 100 % |
| have `1K-JPG` | **2 009** | 99.9 % |
| have `1K-PNG` | **1 981** | 98.5 % |
| have `1K-JPG` but **no** `1K-PNG` | **28** | 1.4 % |
| have `1K-PNG` but no `1K-JPG` | **0** | 0 % |

The 28 without PNG are the oldest-generation assets: `Tiles001–002/007`, `Bricks001–003`, `Fabric001–003`,
`Planks001`, `Paper002`, `Concrete001–002`, `PavingStones001–004`, `WoodFloor001–002`, `Asphalt001–003`,
`Smear001–004`, `Rock001`, `TreeEnd001`.

**Answer to the question asked:** a `_1K-PNG` tier **exists for 15 of 15** materials in this download plan, and for
**1 981 of 2 011** materials overall. ambientCG's lack of PNG is a **28-asset legacy tail, not a general absence**.
The `get?file=` naming scheme `<ID>_<res>-<fmt>.zip` is correct and reliable for everything in this plan.
`technique` distribution also re-measured and identical to the prior doc: `surface-fully-procedural` 1 360 ·
`surface-photogrammetry` **355** · `surface-approximated` 208 · `surface-procedural-bitmap-elements` 52 ·
`surface-photometric-stereo` 36.

---

## 5. LICENCES — re-read this run, operative sentence quoted

**Only two hosts are used: ambientCG and Poly Haven.** No asset in the plan is hosted anywhere else, so no other
host needed a licence audit.

### ambientCG — CC0 1.0 Universal

`https://docs.ambientcg.com/license/` → **HTTP 200**, fetched and de-tagged this run:
> "All ambientCG assets are provided under the **Creative Commons CC0 1.0 Universal License**. This applies to the
> downloadable asset files and the material preview renders shown for each asset on the site."

> "**You can copy, modify, distribute and perform the assets, even for commercial purposes, all without asking
> permission. You can include the raw files in your project, for example a video game.**"

> "You don't need to give credit but I would of course appreciate it, if you did it anyways."

Short-URL form, from the same page: `https://ambientcg.com/a/<id>`, e.g. `https://ambientcg.com/a/PavingStones036`.

### Poly Haven — CC0 (HDRIs, textures **and** 3D models)

`https://polyhaven.com/license` → **HTTP 200**, fetched and de-tagged this run:
> "**All assets (HDRIs, textures and 3D models) on this site are the original work of Poly Haven staff, or artists
> who willingly and directly donate/sell their work to Poly Haven. Our assets are all licensed as CC0**, which is
> effectively Public Domain even in jurisdictions that do not support the Public Domain."

> "**You can use our assets for any purpose, including commercial work. You do not need to give credit or
> attribution when using them (although it is appreciated). You can redistribute them, share them around, include
> them when sharing your own work, or even in a product you sell.**"

**Additional finding this run — the API is explicitly open for commercial use.** `https://polyhaven.com/our-api`
(not `/api-terms`, which **404s**), quoted from the page, dated *18 July 2026*, signed "-Greg":
> "**The Poly Haven API is now free for everyone - including commercial use.** The assets have always been CC0, and
> now the API that serves them is open the same way. If you build something on our live API, all we ask is that
> it's clear to your users that the assets came from Poly Haven :)"
> and the documented example carries a UA header: `curl -H "User-Agent: MyAssetBrowser/1.0" https://api.polyhaven.com/assets`

**One caveat to read honestly, same page:** Poly Haven's site ToS §3.2 lists as prohibited *"any activity that may
disrupt or interfere with the proper functioning of the website, including but not limited to: Web scraping or data
mining without express permission."* §4.1 scopes IP protection to *"All content on this website, **excluding the CC0
assets themselves**"*. Reading: the ToS restriction targets scraping the **site**, while the **CC0 asset files** and
the **documented public API** are explicitly licensed for exactly this use. Still — §6 recommends a bounded rate
rather than a hammering one. Attribution is not required but the API asks you to credit Poly Haven; one line in
`AUDIO_SOURCES.md`-style provenance is cheap insurance.

---

## 6. RATE LIMITING — no throttle observed, bounded rate recommended

**Requests issued this run against the two hosts: 104. `429`: 0. Connection resets: 0. Timeouts: 0. `5xx`: 0.**

| Test | Requests | Delay | Wall | Effective rate | Outcome |
|---|---|---|---|---|---|
| ambientCG front door (same asset, redirect followed) | 12 | 0 ms | 5 s | 2.4 req/s | 12× `200` |
| ambientCG front door | 12 | 250 ms | 6 s | 2.0 req/s | 12× `200` |
| Poly Haven (`dl.polyhaven.org`, 20 distinct files) | 20 | 0 ms | 4 s | 5.0 req/s | 20× `200` |
| Poly Haven | 20 | 150 ms | 4 s | 5.0 req/s | 20× `200` |
| Poly Haven (40 requests, files repeated) | 40 | 100 ms | 7 s | **5.7 req/s** | 40× `200` |

Observations:
- **ambientCG's ceiling is its own latency, not a quota.** Server-side time is ~300 ms per request, so a
  zero-delay loop self-throttles to ≈2–3 req/s. The very first request in the run took 1.2 s (cold DNS/TLS), then
  settled. There is no visible `Retry-After` and no 429 at any rate tested.
- **Poly Haven is much faster and never objected.** TTFB settled at **~40 ms**. The ~980 ms outliers in the 0 ms
  burst line up with `.bin` requests (larger objects, first byte of a real payload).
- Poly Haven's own guidance is to send a **`User-Agent`**; the download script in §8 does.

**Safe rate for main thread's ~25 large downloads:**

| Host | Recommended | Ceiling observed OK | Rationale |
|---|---|---|---|
| ambientCG | **1 request per 1.5 s** | 2.4 req/s, no throttle | 17 requests total — this is trivial volume. 1.5 s spacing costs 25 s and removes all doubt. |
| Poly Haven | **1 request per 250 ms** (≈4/s) | 5.7 req/s, no throttle | 179 files — the larger count. 250 ms spacing ≈ 45 s total. |
| On any `429`/`503` | **back off 30 s, then halve the rate**; max 3 retries | — | Never seen this run, but the handler is written in. |

Total scripted wall time at those rates: **ambientCG ≈ 26 s + Poly Haven ≈ 45 s ≈ 71 s of sleeping**, plus transfer.
At 211.7 MB that is a couple of minutes end to end. There is no reason to parallelise, and parallelism is the one
thing that would actually risk a throttle. **Keep it serial.**

---

## 7. THE DOWNLOAD SCRIPT — ready to run

Save as `E:\GNight\_staging\fetch_scans.ps1` and run it. It creates the destination, checks free space first,
follows the ambientCG redirect, **skips any 404 and continues**, verifies every file's size, and prints a summary.

**The script above was validated in this run, not merely written:**
1. **Parse check** — extracted from this document and run through
   `[System.Management.Automation.Language.Parser]::ParseFile`: **0 errors.** (Two real bugs were found and fixed
   this way: PowerShell has **no `200MB` numeric suffix**, and a parameter named `$host` collides with the
   `$Host` automatic variable. Both are corrected above as `$Margin` and `$hst`.)
2. **Dry run with the transfer stubbed** — `Save()` replaced by a counter so **no asset body was fetched**; only
   the small JSON API `GET`s executed. Result: all 30 models resolved their include sets (5/6/8/14 files each),
   all 8 HDRIs resolved, and the script's own summary printed
   `On disk : 221 979 609 B (211.7 MB)   expected 221 979 609 B` → **`RESULT: COMPLETE - byte-exact.`**
   So the script's internal arithmetic independently reproduces the verified total. A first pass was rejected
   during this check: three batch subtotals in §3.4 were mis-added and have been corrected.

```powershell
#requires -Version 7
# GNight asset fetch - CC0 only, no login, no account.
# URLs and expected byte counts verified live on 2026-09-27 (see Research\scan_download_verification_2026-09-27.md)
$ErrorActionPreference = 'Continue'
$Dest   = 'E:\GNight\_staging\downloads'
$UA     = 'GNightAssetFetcher/1.0'
$SleepA = 1500   # ms between ambientCG requests (measured-safe)
$SleepP = 250    # ms between Poly Haven requests (measured-safe)
$Need   = 221979609   # bytes, verified total
$Margin = [int64](500 * 1MB)   # headroom demanded on E:

New-Item -ItemType Directory -Force -Path $Dest | Out-Null
$free = (Get-PSDrive E).Free
$verdict = if ($free -gt ($Need + $Margin)) { 'OK' } else { 'ABORT - not enough space' }
Write-Host ("FREE {0:N0} B on drive E  /  NEED {1:N0} B  /  VERDICT {2}" -f $free, $Need, $verdict)
if ($free -le ($Need + $Margin)) { throw 'Not enough free space on drive E - aborting before any transfer.' }

$ok = @(); $skip = @(); $fail = @()

function Save([string]$url, [string]$rel, [int64]$exp, [string]$hst) {
    $out = Join-Path $Dest $rel
    if ((Test-Path $out) -and ((Get-Item $out).Length -eq $exp)) { $script:ok += $rel; return }
    $sub = Split-Path $rel -Parent
    if ($sub) { New-Item -ItemType Directory -Force -Path (Join-Path $Dest $sub) | Out-Null }
    try {
        Invoke-WebRequest -Uri $url -OutFile $out -UserAgent $UA -TimeoutSec 300 -MaximumRedirection 5
        $len = (Get-Item $out).Length
        if ($len -eq $exp) { $script:ok += $rel; Write-Host ("  OK    {0,-58} {1,12:N0}" -f $rel, $len) }
        else { $script:fail += "$rel (size $len != expected $exp)"; Write-Host ("  SIZE! {0,-58} {1,12:N0} != {2:N0}" -f $rel, $len, $exp) -ForegroundColor Yellow }
    } catch {
        $code = $null
        if ($_.Exception.Response) { $code = [int]$_.Exception.Response.StatusCode }
        if ($code -eq 404) { $script:skip += $rel; Write-Host ("  SKIP  {0,-58} 404 - continuing" -f $rel) -ForegroundColor DarkGray }
        else { $script:fail += "$rel ($($_.Exception.Message))"; Write-Host ("  FAIL  {0,-58} {1}" -f $rel, $_.Exception.Message) -ForegroundColor Red }
        if (Test-Path $out) { Remove-Item $out -Force -EA SilentlyContinue }
    }
    Start-Sleep -Milliseconds $(if ($hst -eq 'ambientCG') { $SleepA } else { $SleepP })
}

# ---- Poly Haven models: resolve the exact gltf/1k include set, then fetch each file ----
function GetModel([string]$id) {
    try { $j = Invoke-RestMethod "https://api.polyhaven.com/files/$id" -Headers @{ 'User-Agent' = $UA } -TimeoutSec 30 } catch { $script:fail += "$id (api $($_.Exception.Message))"; return }
    $g = $j.gltf.'1k'.gltf
    if (-not $g) { $script:fail += "$id (no gltf/1k)"; return }
    $set = @([pscustomobject]@{ n = "$($id)_1k.gltf"; u = $g.url; s = [int64]$g.size })
    foreach ($p in $g.include.PSObject.Properties) { $set += [pscustomobject]@{ n = $p.Name; u = $p.Value.url; s = [int64]$p.Value.size } }
    $tot = ($set | Measure-Object s -Sum).Sum
    Write-Host ("MODEL {0}  files={1}  expect={2:N0} B" -f $id, $set.Count, $tot)
    foreach ($f in $set) { Save $f.u "$id/$($f.n)" $f.s 'polyhaven' }
}
function GetHdri([string]$id) {
    try { $j = Invoke-RestMethod "https://api.polyhaven.com/files/$id" -Headers @{ 'User-Agent' = $UA } -TimeoutSec 30 } catch { $script:fail += "$id (api $($_.Exception.Message))"; return }
    $h = $j.hdri.'1k'.hdr
    if (-not $h) { $script:fail += "$id (no hdri/1k hdr)"; return }
    Save $h.url "$id/${id}_1k.hdr" ([int64]$h.size) 'polyhaven'
}
function GetMat([string]$id, [string]$attr = '1K-JPG', [int64]$exp = 0) {
    Save "https://ambientcg.com/get?file=$($id)_$($attr).zip" "materials/$($id)_$($attr).zip" $exp 'ambientCG'
}

Write-Host "`n=== TIER 1 - PARK GROUND (breaks the 10 m tiling grid) ===" -ForegroundColor Cyan
GetMat 'Asphalt033'         '1K-JPG' 9722569
GetMat 'Asphalt031'         '1K-JPG' 8699189
GetMat 'PavingStones036'    '1K-JPG' 9354813
GetMat 'PavingStones046'    '1K-JPG' 8341959
GetMat 'PavingStones151'    '1K-JPG' 8736158
GetMat 'Gravel043'          '1K-JPG' 10405844
GetMat 'Ground109'          '1K-JPG' 9101131

Write-Host "`n=== TIER 2 - PARK PROPS + FENCE + DEAD WOOD ===" -ForegroundColor Cyan
foreach ($m in 'concrete_road_barrier','concrete_road_barrier_02','street_lamp_01','street_lamp_02','painted_wooden_bench','modular_street_seating','modular_chainlink_fence','large_iron_gate','dead_tree_trunk','dry_branches_medium_01','dead_quiver_branch_01','planter_box_01') { GetModel $m }

Write-Host "`n=== TIER 3 - FACTORY SHELL ===" -ForegroundColor Cyan
GetMat 'CorrugatedSteel009' '1K-JPG' 3912365
GetMat 'MetalWalkway014'    '1K-JPG' 8551448
GetMat 'Rust004'            '1K-JPG' 8155677

Write-Host "`n=== TIER 4 - FACTORY + TOWER MESHES ===" -ForegroundColor Cyan
foreach ($m in 'rollershutter_door','modular_airduct_rectangular_01','modular_airduct_circular_01','modular_industrial_pipes_01','old_military_crate','wooden_crate_01','steel_frame_shelves_01','barrel_03','wooden_ladder','portable_welding_cart','bench_vice_01','utility_box_01') { GetModel $m }

Write-Host "`n=== TIER 5 - TOWER + HOME SURFACES ===" -ForegroundColor Cyan
GetMat 'Bricks075A'         '1K-JPG' 5556532
GetMat 'Bricks097'          '1K-JPG' 5172084
GetMat 'Plaster007'         '1K-JPG' 8071422
GetMat 'PaintedPlaster017'  '1K-JPG' 4721132
GetMat 'Planks021'          '1K-JPG' 7052612

Write-Host "`n=== TIER 6 - TOWER + HOME OBJECTS ===" -ForegroundColor Cyan
foreach ($m in 'caged_hanging_light','industrial_caged_sconce','pot_enamel_01','barrel_stove','pull_chain_light_socket','russian_food_cans_01') { GetModel $m }

Write-Host "`n=== TIER 7 - ENVIRONMENT / IBL ===" -ForegroundColor Cyan
foreach ($h in 'cobblestone_street_night','kloofendal_overcast','overcast_industrial_courtyard','industrial_workshop_foundry','dresden_station_night','rogland_overcast','rogland_clear_night','urban_alley_01') { GetHdri $h }

Write-Host "`n=== TIER 8 - OPTIONAL ambientCG NIGHT HDRI (bracketed panoramas) ===" -ForegroundColor Cyan
GetMat 'NightSkyHDRI001'        '1K' 3687479
GetMat 'NightEnvironmentHDRI001' '1K' 3434971

$onDisk = (Get-ChildItem $Dest -Recurse -File | Measure-Object Length -Sum).Sum
Write-Host "`n================ SUMMARY ================"
Write-Host ("OK    : {0}" -f $ok.Count)
Write-Host ("SKIP  : {0}  (404, non-fatal)  {1}" -f $skip.Count, ($skip -join ', '))
Write-Host ("FAIL  : {0}  {1}" -f $fail.Count, ($fail -join ' | '))
Write-Host ("On disk : {0:N0} B ({1:N1} MB)   expected {2:N0} B ({3:N1} MB)" -f $onDisk, ($onDisk/1MB), $Need, ($Need/1MB))
Write-Host ("Free now  : {0:N1} GB" -f ((Get-PSDrive E).Free/1GB))
if ($fail.Count -eq 0 -and $onDisk -eq $Need) { Write-Host 'RESULT: COMPLETE - byte-exact.' -ForegroundColor Green }
else { Write-Host 'RESULT: INCOMPLETE - see FAIL above.' -ForegroundColor Red }
```

**Optional extras** (all photogrammetry, all verified from the live API this run; **not** in §5, add only if wanted):

| Asset | URL | Bytes | Closes |
|---|---|---|---|
| `Concrete048` | `https://ambientcg.com/get?file=Concrete048_1K-JPG.zip` | 7 536 748 | §4 "damp concrete" / factory floor |
| `Concrete047A` | `https://ambientcg.com/get?file=Concrete047A_1K-JPG.zip` | 8 614 118 | second concrete set, anti-tiling |
| `Tiles098` | `https://ambientcg.com/get?file=Tiles098_1K-JPG.zip` | 8 560 673 | the linoleum workaround |
| `Bark007` | `https://ambientcg.com/get?file=Bark007_1K-JPG.zip` | 10 003 533 | birch/poplar *bark* (foliage still absent) |
| `Planks039` | `https://ambientcg.com/get?file=Planks039_1K-JPG.zip` | 4 109 128 | second floorboard set |

Extras subtotal **38 824 200 B (37.0 MB)**; grand total with extras **260 803 809 B (248.7 MB)**.

### Free-space check (measured this run)

```
C: used=  735.2 GB  free= 218.5 GB  total= 953.8 GB
E: used=  402.8 GB  free=  44.2 GB  total= 447.0 GB
E:\GNight\_staging           exists
E:\GNight\_staging\downloads DOES NOT exist  -> the script creates it
```

**44.2 GB free vs 211.7 MB needed — 209× headroom.** Not a constraint. Even the 8K disaster tier (7.4 GB) fits.

---

## 8. The 9 known coverage gaps — what the verified set does and does not close

The 9 hard gaps listed in `scan_props_shortlist_2026-09-27.md` §4 coverage summary.

| # | Gap | Covered by the verified set? | Verdict |
|---|---|---|---|
| 1 | **puddle surface** | No | **AUTHORED-ONLY.** No verified asset touches it. Correct call: a puddle is a wetness mask + planar reflection, not a scan. `Ground109`/`Asphalt033` supply the *bed*, not the water. |
| 2 | **bus stop shelter** | No | **AUTHORED-ONLY.** Nothing in the 30 verified models is a shelter. |
| 3 | **Soviet kiosk / pavilion** | No | **AUTHORED-ONLY.** Nothing in the verified set is Soviet-civic. `rollershutter_door` supplies the shutter detail only. |
| 4 | **birch / poplar foliage** | No | **AUTHORED-ONLY — still the worst gap.** The verified set contains **zero** trees: `dead_tree_trunk`, `dry_branches_medium_01`, `dead_quiver_branch_01` are **dead wood**, not foliage, and no species is right for a USSR park. `Bark007` (optional extra) is *bark texture only* and does not change this. |
| 5 | **park signage** | No | **AUTHORED-ONLY.** No verified asset is a sign. |
| 6 | **pallet** | No | **AUTHORED-ONLY.** `old_military_crate` / `wooden_crate_01` are crates, not pallets. |
| 7 | **cable spool** | No | **AUTHORED-ONLY.** Nothing in the verified set is a spool or reel. |
| 8 | **cast-iron radiator** | No | **AUTHORED-ONLY.** Nothing in the verified set is a radiator. It remains the signature Soviet-flat object with no free source. |
| 9 | **ceiling rose** | No | **AUTHORED-ONLY.** Nothing in the verified set is a ceiling fitting. |

**Score: 0 of 9 closed by downloading. 9 of 9 remain authored-only.** This is not a failure of the batch — it
confirms the source doc's shape claim. Every one of the 9 is a *Soviet domestic/civic object or vegetation*, and
neither surviving CC0 host has a reason to own them: ambientCG is a surface library (34 3D models, all fruit,
bread and a stick) and Poly Haven is architecture-VIS furniture. **The verified set is 100 % usable and 0 % of the
gap list.** Main thread should plan the 9 as modelling work now, in parallel with the download, not after it.

**Partially helped, not closed:** picket fence (only `modular_chainlink_fence`, wrong period) · statue plinth
(`planter_box_01`, re-proportion in-engine) · samovar (only `pot_enamel_01`) · curtain mesh (textures only) ·
window frame (only `rollershutter_door` shutters) · cast-iron stove (only `barrel_stove`).

---

## 9. 1K-first — sanity check, with the 2K upgrade set

**Confirmed: 1K-first is right.** Three independent reasons, all grounded:

1. **VRAM headroom is enormous at 1K.** The project's boot-time texture pool is `4566 MB` on an 8 GB RTX 3070.
   A 1K ambientCG set (5 maps, BC7/BC5 8bpp, mips ×1.333) is **≈7.0 MB**; 19 such materials ≈ **133 MB ≈ 3 % of
   the pool**. Even 2K for everything (19 × ≈28 MB ≈ 532 MB) is only 12 %. **8K would be ≈8 501 MB = 186 % of the
   pool — impossible.** The tier is the only real lever, and it is free to choose.
2. **Download size.** 15 materials at 1K-JPG = **115.6 MB** measured. The same set at 8K-JPG would be **7.4 GB**
   per the source doc. At 2K the full 8-asset set measured **207 590 787 B (198.0 MB)** this run.
3. **Gameplay distance.** The camera sits at gameplay distance and the flashlight cone is the key light, so 1K
   on anything that repeats past ~2 m is visually indistinguishable from 2K once mip-filtered.

**The 2K upgrade set — only surfaces actually inspected up close.** Verified this run, all `200` via the same
302→CDN path, byte-exact:

| Priority | Asset | 2K-JPG URL | Bytes | Why this one |
|---|---|---|---|---|
| **1** | `Asphalt033` | `…/get?file=Asphalt033_2K-JPG.zip` | **35 886 238** | The park ground under the flashlight cone — the single most-looked-at surface in the game, and the one the 10 m tiling grid is judged against. |
| **2** | `PaintedPlaster017` | `…/get?file=PaintedPlaster017_2K-JPG.zip` | **14 871 615** | Grandma's flat: 30 years of cooking-smoke oil paint, read at arm's length in the dawn level. The only surface the player stands nose-to. |
| **3** | `Bricks075A` | `…/get?file=Bricks075A_2K-JPG.zip` | **17 045 875** | Brick is absent from the project entirely, so the first brick the player ever sees is a hero moment. The factory ruin wall is the other brick read. |
| | | **3-surface total** | **67 803 728 B (64.7 MB)** | +≈63 MB VRAM — 1.4 % of the pool. |

**Available if a PIE screenshot later demands it** (all `200`, verified this run — do not fetch speculatively):
`PavingStones036_2K-JPG` 33 823 270 · `Gravel043_2K-JPG` 35 913 142 · `Ground109_2K-JPG` 31 761 974 ·
`Plaster007_2K-JPG` 27 851 755 · `CorrugatedSteel009_2K-JPG` 10 436 918. (8-surface 2K set = 198.0 MB.)

**Do NOT fetch:** any `*_8K*`, `*_12K*`, `*_16K*` URL. Four of these materials publish 12K and two publish 16K;
single 16K PNG files reach ~2 GB. And do not fetch PNG at 1K unless a specific reason appears — it is ~2.1× the
JPG at every tier and buys lossless albedo that this project does not need.

---

## 10. What was NOT verified this run — `UNVERIFIED`, do not read as cleared

1. **No asset body was downloaded, nothing opened in a viewer, no render made.** Every "fit" judgement in §8/§9
   rests on asset **names and measured metadata**, not on looking. The coverage verdicts are
   **catalogue-verified, not visually verified** — the project's standing eyes-after-every-iteration rule still
   applies in PIE before anything is committed.
2. **`street_lamp_01` / `street_lamp_02` silhouettes** — a modern LED column would violate the no-modern-street-
   furniture rule. Judged by name only.
3. **`painted_wooden_bench` silhouette** — the source doc itself names this bench as "the giveaway". Uninspected.
4. **`old_military_crate` contents** — ordnance risk flagged by the predecessor audit; a different set, same
   class of risk. Inspect the mesh before use.
5. **`Rust004` is `surface-fully-procedural`, confirmed again from the live API this run.** It is not a scan and
   the docs must not call it one. It is nonetheless the only rust in the 2 011 catalogue.
6. **The 5-map assumption** behind every VRAM figure in §9 (Color/Normal/Roughness/AO/Displacement) — **no archive
   was extracted**, per the no-download constraint. Verify the actual map list on first extraction and re-derive.
7. **8 HDRIs — do any read as Soviet?** Judged by filename only. No HDRI was viewed. `dresden_station_night` is
   the closest geography available.
8. **`concrete_road_barrier` markings** — confirm no modern reflective striping.
9. **Map counts for Poly Haven sets** are known exactly (5/6/8/14 files per model, from the API `include` list),
   but the **texture-to-material mapping inside each `.gltf`** was not parsed. Import and confirm.
10. **The ambientCG CDN token lifetime is unknown.** Tokens were observed to be regenerated per request. Whether a
    token stays valid for hours was not tested, and it does not matter — the script always uses `get?file=`.
11. **Long-run throttle behaviour is unknown.** 104 requests over ~3 minutes found nothing; a 25-minute
    continuous download was not simulated. §6's bounded rate is a precaution, not a measured threshold.
12. **No other host needed a licence audit** because no other host is used. If main thread adds a source, the
    licence must be read *before* the asset is inserted, per the project's standing rule.

---

## 11. Provenance of this run

- **Requests made:** 104 HEAD against ambientCG + Poly Haven, plus 41 small JSON `GET`s (ambientCG API ×22,
  Poly Haven API ×38) and 3 licence/doc page fetches. **Zero asset bodies fetched, zero files written outside
  this one.**
- **Every status in §2/§3 came from a request issued in this run.** No result is carried forward from the previous
  run. Where this run *contradicts* the previous run, §0.1 and §4 say so and give the current measurement.
- **Discards:** one catalogue re-derivation attempt from the exported CSV was discarded — flattening nested
  `downloads` JSON through CSV corrupted the tier lists and produced a nonsense "no 1K-JPG" set. The §4 numbers
  come from the in-memory pass over live API JSON, which is the authoritative one.
- **Proxy:** `http://127.0.0.1:4444` was **not needed** — every request succeeded direct. Recorded because the
  task asked for the exact form used; if a future run sees failures, the proxy is the first fallback.
- **Untouched:** nothing in `E:\GNight` was modified except the creation of this file. No UE Editor, no MCP
  :8000, no `.tools`, no `Content/`, no `Config/`, no other `Research/` file. No downloads. No accounts.
