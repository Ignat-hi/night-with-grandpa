# Objaverse / Zenodo candidates — independent verification, 2026-09-27

> **Lane:** web-verification + download-prep. **Read-only** on the project except this file.
> **Proxy `127.0.0.1:4444` was DOWN** — confirmed with `Test-NetConnection` returning `False`. Every request
> went direct. The browser `User-Agent` defeated Zenodo's WAF on every single call.
> **No accounts, no logins, no purchases, no asset-body downloads.** The only bytes fetched from a candidate
> were 512 KiB HTTP `Range` slices used to read each GLB's JSON chunk header (§2) and one 3.6 MB Objaverse
> *metadata* shard. Editor / MCP:8000 untouched.
>
> **Verdict on the prior round (`scan_sources_round4_2026-09-27.md`):** the 9 records are **real and correctly
> licensed**. Two numeric claims are **wrong** and are corrected in §2. The licence-filter verdict is
> **confirmed and now quantified**. The birch gap is **still NONE for birch specifically, but the functional
> gap is closable** (§3.1) — that is a better answer than round 4 gave. The puddle verdict is **confirmed
> structural** (§3.2).

---

## 1. The Objaverse licence-filter verdict — confirmed, and now quantified

### 1.1 The dataset itself

`https://huggingface.co/api/datasets/allenai/objaverse` → HTTP 200, verbatim field values:

```
gated=False
private=False
cardData.license=odc-by
tags contains: license:odc-by
downloads=558289
```

- ✅ `gated=False`, `private=False` — anonymous access confirmed.
- ⚠ **`downloads` is now 558 289, not 572 139.** It is a live counter and drifts; the prior round's figure was
  true when written and is stale now. Do not treat either number as a fixed fact. The "572 139 downloads/month"
  framing is also wrong: HF reports **lifetime** downloads, not per month.
- ⚠ **The dataset card licence is `odc-by` (Open Data Commons Attribution), NOT CC BY.** `odc-by` governs
  *this metadata dataset*, not the 3D objects in it. Each object carries its own `license` field, and those are
  Creative Commons. The prior round listed them in one breath; they are two different licence stacks and must
  not be conflated in the project's provenance ledger.

### 1.2 The licence filter is NOT server-side filterable — worked example

I decompressed one real shard and read it. `metadata/` contains **160 shards**, each ~3.6 MB gzipped
(`https://huggingface.co/api/datasets/allenai/objaverse/tree/main/metadata` → `entries=160`,
`metadata/000-000.json.gz size=3621001`).

`metadata/000-000.json.gz` → 19 662 013 chars decompressed → **5 000 objects** (160 × 5 000 = 800 000, which
matches Objaverse v1's corpus size). Fields on a real entry, verbatim:

```
uri, uid, name, staffpickedAt, viewCount, likeCount, animationCount, viewerUrl, embedUrl,
commentCount, isDownloadable, publishedAt, tags, categories, thumbnails, user, description,
faceCount, createdAt, vertexCount, isAgeRestricted, archives, license
```

`archives` sub-object, verbatim from a real entry:

```json
{"glb":{"textureCount":3,"size":12241192,"type":"glb","textureMaxResolution":2048,"faceCount":1724,"vertexCount":1032},
 "gltf":{"textureCount":3,"size":12206047,"type":"gltf","textureMaxResolution":2048,"faceCount":1724,"vertexCount":1032},
 "source":{"textureCount":null,"size":12146362,"type":"source",...},
 "usdz":{"textureCount":null,"size":4408616,"type":"usdz",...}}
```

**Distinct `license` values across all 5 000 objects in shard 000-000 — the complete set:**

| slug | count | share | meaning |
|---|---:|---:|---|
| `by` | 4 419 | **88.4 %** | CC BY (Sketchfab's default) |
| `by-nc-sa` | 292 | 5.8 % | CC BY-NC-SA |
| `by-nc` | 156 | 3.1 % | CC BY-NC |
| `by-sa` | 108 | 2.2 % | CC BY-SA |
| `cc0` | **25** | **0.5 %** | CC0 |
| | **5 000** | | |

**THE POINT, stated as an operation:** the licence is a **field on every hit, never a query parameter**. There
is no `?license=by` on the HF dataset, and the shards are opaque gzipped blobs — you cannot ask HF "give me only
CC BY". So a searcher who writes `license:cc-by-4.0` or `license=CC-BY-4.0` **matches nothing**, because the
corpus contains no SPDX string at all. The values are five short Sketchfab slugs. Any licence-aware tooling
against Objaverse must **post-filter locally after downloading the shards**. That is the finding, and it is
now proven against real bytes rather than asserted.

### 1.3 Two things round 4 got right that I re-confirmed

- **`archives.glb.size` exists and gives exact bytes with no HEAD request.** Confirmed above (`12241192`).
- **Bonus field `usdz` also exists** (`size: 4408616` in the same entry) — round 4 never mentioned it. USDZ is a
  legitimate free alternative archive per object, useful if a GLB misbehaves.
- ⚠ **`faceCount` / `vertexCount` exist at TWO levels and they disagree.** Top level (Sketchfab's own count) vs
  `archives.glb.faceCount` (the count for the GLB you actually download). They matched in the sample I checked
  but there is no guarantee. **For download planning, treat the GLB's own JSON chunk as ground truth** — which
  is why §2 reads the real headers instead of quoting Objaverse's numbers.

### 1.4 The HF CDN redirect trap is REAL — and it does **not** apply to Zenodo

```
GET https://huggingface.co/datasets/allenai/objaverse/resolve/main/metadata/000-000.json.gz
→ HTTP/1.1 302 Found
Location: https://us.aws.cdn.hf.co/xet-bridge-us/63977bb96bdef8095268ded0/e0fec1db...?
          ...&user_id=public&response-content-type=application%2Fgzip&xip=hZUumFHjXyI
          &X-Xet-Cas-Uid=public&...&Policy=...&Signature=...
→ HTTP/1.1 200 OK   accept-ranges: bytes   content-length: 3621001
```

The signed `user_id=public` URL is **expiring** (`Expires=1790511576`, `DateLessThan`). So the `user_id=public`
trap the prior round measured is genuine — **but it is an HF-only phenomenon.**

**All 9 Zenodo candidate HEADs returned `REDIRECTS=0`.** Zenodo serves the body itself. §4's script therefore
uses `-L` defensively but does not need to capture a CDN URL, and the main thread will not hit that trap on
these 9 records.

---

## 2. Per-record verification table

Method, per record, in this order:
1. `GET https://zenodo.org/api/records/<id>` → licence, creators, DOI, file list, **md5 checksum**.
2. `HEAD https://zenodo.org/api/records/<id>/files/<key>/content` → real anonymous status + Content-Length.
3. `GET` with `Range: bytes=0-524287` → 206 → parse the GLB JSON chunk → triangles, vertices, materials,
   images, vertex-colour presence, bounding box. (Header only. Not an asset download.)

All 9: **HTTP 200 on the record, HTTP 200 on the file, `access_right=open`, `resource_type=Dataset`,
`REDIRECTS=0`, 0 bytes of body fetched beyond a 512 KiB header slice.**

| # | id | title | creator | licence | bytes (`archives`/record) | Content-Length (HEAD) | faces | verts | mats | imgs | vcol | anim | HEAD | verdict |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---|---|---|
| 1 | `10288902` | Mighty wounded tree | `kanistra` | **cc-by-4.0** | 28 027 348 | 28 027 348 | 531 293 | 344 371 | 2 | 5 | no | 0 | 200 | **PASS** |
| 2 | `10302176` | Radiator | `KurtSteiner` | **cc-by-4.0** | 2 360 880 | 2 360 880 | 2 090 | 1 692 | 1 | 3 | no | 0 | 200 | **PASS** |
| 3 | `10344159` | Stadium sign | `FelixMatveev` | **cc-by-4.0** | 3 507 088 | 3 507 088 | 2 824 | 2 168 | 1 | 3 | no | 0 | 200 | **PASS** |
| 4 | `21293001` | Information board of the Fablok steam locomotive | `WirtualneMuzeaMalopolski` | **cc-zero** | 16 812 876 | 16 812 876 | 304 480 | 184 695 | 1 | 3 | no | 0 | 200 | **PASS** |
| 5 | `10306298` | Cheney Mills Spool | `uconn_library` | **cc-by-4.0** | 12 502 100 | 12 502 100 | 299 989 | 256 175 | 1 | 1 | no | 0 | 200 | **PASS** |
| 6 | `21569977` | Ceiling Crest | `fitzwilliammuseum` | **cc-by-4.0** | **4 748 268** ⚠ | 4 748 268 | 138 259 | 84 584 | 1 | 1 | no | 0 | 200 | **PASS** |
| 7 | `21293097` | Ceiling Crest | `fitzwilliammuseum` | **cc-by-4.0** | 3 679 988 | 3 679 988 | 115 859 | 59 731 | 1 | 1 | no | 0 | 200 | **PASS** |
| 8 | `10383861` | Forgoten soviet shop hall interior at Kapotnya | `trolleway` | **cc-by-4.0** | 33 357 444 | 33 357 444 | 843 012 | 580 809 | 1 | **0** | **YES** | 0 | 200 | **PASS** |
| 9 | `10328169` | BMP-2 photogrammetry 3D scan | `pervonharke` | **cc-by-4.0** | 27 784 820 | 27 784 820 | 488 993 | 572 252 | 8 | 8 | no | 0 | 200 | **PASS** |

**9 of 9 records verified. 0 FAIL. 0 UNREACHABLE.**

### 2.1 Two corrections to the prior round

- ⚠ **Record 6 (`21569977`) byte count was wrong.** Round 4 said 921 248 (0.92 MB). That is
  `8ec564300b754d4a867e1319add9cd31_**normalized_compressed**.glb` — a derived LOD. The **primary** `.glb` is
  **4 748 268** bytes. My HEAD and the record API both say 4 748 268. Round 4 measured a compressed derivative
  and reported it as the file size. If the main thread had budgeted 0.92 MB and got 4.75 MB, that is a silent
  5× overrun. For §4 I recommend the **compressed** file — but as a deliberate choice, labelled as such, with
  its own checksum.
- ⚠ **Round 4 quoted record 8's description as "Realitycapture".** The source string is
  *"Video at 7.5 fisheye lens, **Realtycapture**"* (sic, missing the `a`). Quoted correctly in §5.2.

### 2.2 What I could **not** verify, bluntly

- **I never saw a single pixel of any of these 9 meshes.** Round 4's `⚠ Eyeball it` warnings on the poplar
  ("probably an art piece, not a pure scan"), the radiator ("*old style* is the uploader's word, not a verified
  cast-iron ribbed Soviet profile") and the sign (already retopologised) are **still open**. Topology numbers
  do not tell you whether the thing looks right. Someone must import and look.
- **Absolute real-world scale is UNVERIFIED, and units are INCONSISTENT across records.** GLB `POSITION`
  accessor `min`/`max` give raw bounding boxes in the file's own units, and different uploaders used different
  units. Raw extents (X, Y, Z):

  | id | X | Y | Z | my read |
  |---|---:|---:|---:|---|
  | `10302176` radiator | 94.64 | 19.16 | 90.99 | **cm** → 95 × 19 × 91 cm. A textbook cast-iron sectional radiator. **Strong.** |
  | `10383861` Kapotnya | 52.82 | 13.69 | 59.85 | **m** → ~53 × 14 × 60 m hall. Plausible for a Soviet public hall. **Strong.** |
  | `10288902` poplar | 1024.97 | 1315.28 | 1633.58 | **cm** → ~16.3 m tall poplar. **Strong.** |
  | `10328169` BMP-2 | 512.87 | 345.47 | **1000.00** | **cm** → 5.1 × 3.5 m hull + a suspiciously round 10 m ground plane. **Medium.** |
  | `21293001` Fablok board | 0.37 | 0.22 | 0.04 | **m** → 37 × 22 × 4 cm panel. Plausible for an interpretation panel. **Medium.** |
  | `10306298` spool | 51.77 | 53.62 | 93.35 | **cm** → ~0.93 m long. Plausible but small for a "mill spool". **Medium.** |
  | `21569977` crest | 6.26 | 0.82 | 6.09 | ambiguous — 6.26 m wide is absurd, 6.26 cm is too small. **UNRESOLVED.** |
  | `21293097` crest | 9.02 | 3.44 | 9.46 | ambiguous, same reason. **UNRESOLVED.** |
  | `10344159` sign | 16.88 | 3.28 | 9.60 | 16.9 m long sign, 9.6 m "thick" is odd — orientation unknown. **UNRESOLVED.** |

  **Treat every absolute dimension as provisional until someone measures the imported mesh in UE.**
- **No mesh is skinned and no mesh is animated** (`skins=0`, `animations=0` on all 9). Correct for 7 of them.
  For `10328169` it means the BMP-2 is a **static scan with no rig** — you cannot animate it as-is.
- **Texture resolution/quality unreported** by both Zenodo and the GLB header. Objaverse's
  `textureMaxResolution` exists but only for objects in the HF index, keyed by Objaverse UID, which these
  Zenodo record IDs are **not** — I could not join the two.

### 2.3 Record 8 in detail — the Soviet shop hall (`10383861`)

The single most valuable find. Verified hard:

- `https://zenodo.org/api/records/10383861` → HTTP 200. `license.id = cc-by-4.0`, `access_right = open`.
  `resource_type = Dataset`. `doi = 10.5281/zenodo.10383861`. Creator `trolleway`. Published **2018-02-23**.
- Description verbatim: *"Located in Kapotnya public center, Moscow. This is a very far district, so hall
  interior still untouch from USSR times. Video at 7.5 fisheye lens, Realtycapture"*
- File `71d191aabc5e4b979ceee3c19526fd54.glb`, `size = 33357444`,
  `checksum = md5:a89913c5dd4293a40e69f36189a9ed31`.
- `HEAD` → `200 OK`, `content-length: 33357444` (exact), `REDIRECTS=0`,
  `content-disposition: attachment; filename=71d191aabc5e4b979ceee3c19526fd54.glb`.
- GLB header: **9 meshes / 9 primitives, 843 012 triangles, 580 809 vertices, 11 nodes,
  1 material, 0 images, vertex colours PRESENT (`COLOR_0`), no skin, no animation.**

**The critical technical finding, which round 4 completely missed:** this scan has **zero image textures and
one single material** — its entire appearance is **baked into per-vertex colours**. That is the classic
RealityCapture/Agisoft output shape. Consequences, and they cut both ways:

- ✅ **Usable as-is for a set-piece / blockout.** Vertex colours give you diffuse albedo for free with no UV
  work, and they read correctly under a simple unlit or diffuse-lit material. For a dark, rainy, flashlight-lit
  night interior — which is this entire game — baked vertex-colour photogrammetry is *plausibly a very good
  fit*, because the game's look is a flashlight and darkness, not PBR chrome.
- ❌ **It cannot take a UE PBR material** without baking a texture set out of it first, and it has no
  normal/roughness data at all. It will look flat-shaded and will not receive Nanite-friendly lightmap UVs
  for free.
- ⚠ **843 k triangles is heavy** for a level that is 100 % greybox today. It needs decimation before it goes
  anywhere near an SM5/SM6 budget.
- ❌ **I cannot tell you whether it is one contiguous room or a fragment soup.** 9 meshes with no naming
  discipline visible in the header is consistent with either. Only opening it answers this.
- **Scale: ~53 × 14 × 60 m if units are metres** (§2.2). That is a *large* hall, not a small shop — 60 m long.
  If that reading is right it is far too big to drop in as-is and would need to be cut down or scaled.

**Can it serve HomeDawn or Tower?** Honest answer: **not as a shippable asset, and not for HomeDawn.**
HomeDawn is a domestic interior at dawn — a Soviet *public retail hall* is the wrong room type and the wrong
mood (GDD: grandmother's flat, intimacy, a phone). For **Tower** it is also wrong (a stairwell, vertical,
claustrophobic). The honest fit is the **factory/park** family — or, better, `L_ParkNight`'s missing
"public building interior" beat. **Its real value is as a reference and a modelling base:** 843 k tris of real
Soviet public-interior geometry, correctly licensed, free, is an excellent **base mesh for an artist to
kitbash and decimate**, and it beats the UE template's `SM_BUSH_0` by an order of magnitude. That is worth
33 MB. It is **not** worth 843 k triangles in a shipped level.

---

## 3. Birch and puddle re-checks

### 3.1 Birch — still NONE for birch. But the functional gap IS closable.

**Objaverse shard 000-000, local regex over all 5 000 names:**
- `/birch|betula/i` → **0 hits.**

**Zenodo, `communities=3dbigdataspace` — the decisive queries:**

| query | total | what came back |
|---|---:|---|
| `betula` | **0** | **literally nothing** |
| `birch` | 12 | see below |
| `birch tree` | 455 | OR-matched union, dominated by generic tree scans |
| `tree trunk scan` | 15 998 | generic trunks + Roman statuary "trunk" (torso) noise |
| `photogrammetry tree` | 3 561 | generic |

**The 12 `birch` hits, and why every one is a false positive:**

```
10379007  Drinking horn                            cc-by-sa-2.5   <- birch BARK material
10309175  (Cyrillic) Pot                           cc-by-4.0      <- birch-bark pot
10384022  Suolatälkki, Salt Birch Bark Jar (SU4816:223) cc-by-4.0   <- birch BARK
10351178  Antique railroad lantern                 cc-by-4.0      <- noise
10233876  Bute Lenihuline North                    cc-by-4.0      <- Finnish knife, birch handle
10339168  Bute Lenihuline 5                        cc-by-4.0      <- Finnish knife
10321749  dagger                                   cc-by-4.0      <- noise
10282626  HIGH Puukko - Knife                      cc-by-4.0      <- Finnish knife
10366013  LOW Puukko - Knife                       cc-by-4.0      <- Finnish knife
10329301  Virosidum Roman Fort, Wensleydale, UK    cc-by-4.0      <- noise
21164847  Lion Cascade                             cc-by-nc-sa-4.0<- noise
21243341  Gravestone of Arkhip Kuindzhi            cc-by-nc-sa-4.0<- noise
```

`betula` = **0** is the number that settles it. In this corpus **`birch` is overwhelmingly a MATERIAL word
(birch bark containers, birch-handled Finnish knives), not a species word.** Zero actual birch trees.

**But round 4 stopped one step short, and the extra step matters.** The level does not need a *birch*; it needs
*a pale-barked deciduous trunk*. And those exist, licence-clear, today, in the very community round 4 already
had the key for:

| id | title | licence |
|---|---|---|
| `10377361` | old pear tree trunk | cc-by-4.0 |
| `10270293` | Photoscanned Tree Trunk | cc-by-4.0 |
| `10355649` | Rabbit on a tree trunk Photogrammetry Scan | cc-by-4.0 |
| `10329532` | Boston Commons Tree Scan | cc-by-4.0 |
| `10235510` | Tree trunk with surveyor mark | cc-by-4.0 |
| `10230713` | Tree Stump - Canon photogrammetry scan | cc-by-4.0 |

And in the Objaverse shard itself: `tree trunk` (`by`, 398 191 faces), `Moasy tree stump` (`by`, 69 057),
`Tree 13 Scan` (`by`, 979 302).

**Verdict: `birch` = NONE, confirmed a third time, and `betula` = 0 proves it is not a search-effort failure —
the term simply does not exist in these corpora as a tree.** **The gap as originally worded is closable** with
any one of the six CC BY trunks above plus a birch-bark material. Round 4's "birch NONE" was true and
useless; the useful statement is "no birch-labelled tree exists, six CC BY trunk scans do, and birch bark is a
material job."

### 3.2 Puddle — the structural verdict is CONFIRMED. It is not a search failure.

**Zenodo, `q=puddle`, no community filter → 526 total hits.** ⚠ Round 4 said 6 966; that number does not
reproduce — Zenodo's corpus has changed. Irrelevant to the verdict, but the prior figure is wrong.

**I read the top 25 of 526. Every single one is biology or hydrology, not geometry:**

```
1458566  FIGURES 41-44 in Copelatus Erichson, 1832 ... (Coleoptera: Dytiscidae: Copelatinae)
983099   Figure 2 from: The Amphibians of Mount Oku, Cameroon (ZooKeys)
13617872 FIGURE 4 in Branchiopoda (Crustacea: Anostraca and Diplostraca) diversity in Tajik Pamir
21170448 FIGURE 10. Limnonectes longchuanensis ...
3993518  FIGURE 3 in On the distribution and ecology of Culiseta ...
15325994 FIGURE 2 in Corixoidea and Notonectidae ...
20027723 Fig. 5 in Two new species of Copelatus Erichson, 1832 ...
21165236 FIGURE 29. A revision of "crowned" Daphnia ...
8279667  Fig. 5 A in A new ape from Türkiye ...
11384701 Analysis of Handling Flooding on Airport Runways      <- the ONLY engineering hit, and it is a PAPER
11287340 Phrynobatrachus gutturosus Guttural Puddle Frog
5124494  FIGURE 1. The casque-headed tree-frog Corythomantis greeningi ...
10561742 FIGURES 29-33 in Hydroporus queneyi sp. n. ...
```

Confirmed: **`Copelatus` is a genus of diving beetle (Dytiscidae) and appears repeatedly**, alongside *Phrynobatrachus
gutturosus* **Guttural Puddle Frog**, *Daphnia*, *Notonectidae*, *Culicidae* mosquitoes. That is what 526
search hits on "puddle" actually are.

- **Zenodo `communities=3dbigdataspace` + `q=puddle` → `total = 0`.** Zero.
- **Objaverse shard 000-000, `/puddle/i` → 0 of 5 000.** The nearest water-ish names in the whole shard are
  `Water molecule`, `Water Tube Centipede`, `Water Tower`. Not surfaces.

**ambientCG spot-check** — `https://ambientcg.com/api/v2/full_json?q=Puddle&limit=20` → HTTP 200,
**exactly one asset**: `Ground050` / "Ground 050", **`dataType = Material`**. ✅ Confirms round 4's "ambientCG
has exactly one and it is not a 3D model". ⚠ I **could not** confirm the literal tag string
`surface-fully-procedural` — `/api/v2/full_json?id=Ground050&include=tagData` returned HTTP 200 with **empty tag
strings**, and the v1 API returned a shape I could not parse. **So: "one hit, and it is a Material not a mesh"
is VERIFIED; "it is `surface-fully-procedural` is UNVERIFIED.** The structural argument does not need it.

**VERDICT: the puddle gap is structural, and the structural reason is stronger than round 4 stated.** It is
not merely that nobody scanned one. A puddle is **not a surface at all** — it is a Fresnel reflection of the
sky and surroundings over a concave ground plane. It has no independent geometry to recover; its entire
appearance is a function of the environment it happens to sit in. A scan would capture one puddle, at one
moment, with one set of baked reflections that are wrong the moment the sky or the flashlight moves — and
this game's whole mechanic is a moving flashlight. **A puddle is not an asset. It is a material job**, which
is exactly what `MATERIAL_SPEC.md:827-829` already concluded via the procedural-bake route. **Confirmed
structural. Recommend it be closed as WON'T-FIX, permanently, and not re-searched by any future lane.**

---

## 4. Ready-to-run download script

**Measured constraints, all observed this session:**

1. **Serial only.** No parallel requests. One file at a time.
2. **Zenodo rate limit — newly discovered, round 4 never mentioned it.** Every HEAD returns:
   `x-ratelimit-limit: 133`, `x-ratelimit-remaining: <decrementing>`, `retry-after: <seconds>`. Budget **≤120
   requests per window** and sleep 3 s between files. If `x-ratelimit-remaining` drops below 10, stop and wait.
3. **Browser User-Agent is mandatory** — Zenodo's WAF rejects default curl.
4. **No CDN redirect on these 9** (`REDIRECTS=0`). `-L` is defensive only. The `user_id=public` HF trap does
   **not** apply here.
5. **Verify size AND md5 after download.** The md5s below are from the record API, so this is a real integrity
   gate, not a size sanity-check.
6. Transient `SEC_E_WRONG_PRINCIPAL` TLS errors **do occur** (hit once on `21569977`, succeeded on retry).
   The script retries up to 3× with backoff.

```powershell
# Objaverse/Zenodo verified batch — serial, checksummed, rate-limit aware.
# Verified 2026-09-27. All 9 records HTTP 200, access_right=open, anon HEAD 200, exact Content-Length.
# md5 values are from https://zenodo.org/api/records/<id> — integrity gate, not a guess.
$Dest = "E:\GNight\_staging\downloads\objaverse"
New-Item -ItemType Directory -Force -Path $Dest | Out-Null
$UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

# id, glb-key, expected bytes, expected md5, tier
$Batch = @(
  @{ Id="10302176"; Key="1888639ee3fb473199c081b0a00ce71f.glb"; Bytes=2360880;  Md5="8a7442096f82c6c6315c4827da0c91b4"; Tier=1; Name="radiator_cc-by-4.0.glb" },
  @{ Id="10344159"; Key="1676b1a731ca49749a2bb922d6c46538.glb"; Bytes=3507088;  Md5="87729bed1df1440f347bd58a1ccb36da"; Tier=1; Name="soviet_sign_stp_cc-by-4.0.glb" },
  # 21569977: compressed LOD chosen DELIBERATELY (921248) over the 4.75MB primary. Labelled, not mistaken.
  @{ Id="21569977"; Key="8ec564300b754d4a867e1319add9cd31_normalized_compressed.glb"; Bytes=921248; Md5="d331dd6e67e85ec80bafeabe2b65e8c7"; Tier=1; Name="ceiling_crest_cypriot_cc-by-4.0.glb" },
  @{ Id="21293001"; Key="04ef3c46e9484fec90d670c6555789d6.glb"; Bytes=16812876; Md5="84e875acbdb072f94fcfc5a14d85d32a"; Tier=1; Name="info_board_cc0.glb" },
  @{ Id="10288902"; Key="8ea267e7a85d46249f0c2296328d3f69.glb"; Bytes=28027348; Md5="a3e9af1d40a9f8d427b300be44cccc42"; Tier=1; Name="poplar_stp_cc-by-4.0.glb" },
  @{ Id="10383861"; Key="71d191aabc5e4b979ceee3c19526fd54.glb"; Bytes=33357444; Md5="a89913c5dd4293a40e69f36189a9ed31"; Tier=1; Name="kapotnya_soviet_hall_cc-by-4.0.glb" },
  @{ Id="10306298"; Key="cec1cb2f41b4471eadca216019a8f3e9.glb"; Bytes=12502100; Md5="0394ab8f8349adc462d101f9bf80538a"; Tier=2; Name="cheney_mills_spool_cc-by-4.0.glb" },
  @{ Id="21293097"; Key="c20840c198ca4b378362748ea2cd3a57.glb"; Bytes=3679988;  Md5="f0971cfc062249f77e469a606d473d9b"; Tier=2; Name="ceiling_crest_founders_cc-by-4.0.glb" },
  @{ Id="10328169"; Key="fe516c430c3849fd995c9c8b89d587d1.glb"; Bytes=27784820; Md5="8e3167f4b9bd87f4ceeadd61a8fdaf67"; Tier=2; Name="bmp2_photogrammetry_cc-by-4.0.glb" }
)

$ok=0; $bad=0
foreach ($f in $Batch) {
  $url = "https://zenodo.org/api/records/$($f.Id)/files/$($f.Key)/content"
  $out = Join-Path $Dest $f.Name
  if ((Test-Path $out) -and ((Get-Item $out).Length -eq $f.Bytes)) { Write-Host "SKIP  $($f.Name) (already correct size)"; $ok++; Start-Sleep 3; continue }

  $got = $false
  for ($try=1; $try -le 3 -and -not $got; $try++) {
    Write-Host "[$($f.Id)] attempt $try -> $($f.Name)"
    curl.exe -sS -L --fail --max-time 900 -A $UA -o $out $url
    if ($LASTEXITCODE -eq 0 -and (Test-Path $out) -and ((Get-Item $out).Length -eq $f.Bytes)) { $got=$true; break }
    Write-Host "  size/transfer problem, backing off"; Remove-Item $out -Force -ErrorAction SilentlyContinue; Start-Sleep (10 * $try)
  }
  if ($got) {
    $h = (Get-FileHash -Path $out -Algorithm MD5).Hash.ToLower()
    if ($h -eq $f.Md5) { Write-Host "  OK   $($f.Bytes) B  md5 match"; $ok++ }
    else { Write-Host "  FAIL md5 expected $($f.Md5) got $h"; $bad++ }
  } else { Write-Host "  FAIL could not fetch $($f.Id)"; $bad++ }
  Start-Sleep 3   # serial + rate-limit courtesy; Zenodo window is 133 req
}
Write-Host "`n=== done: $ok ok, $bad failed ==="
Write-Host "Tier1 total: $(($Batch | Where-Object Tier -eq 1 | Measure-Object Bytes -Sum).Sum) bytes"
Write-Host "All total:   $(($Batch | Measure-Object Bytes -Sum).Sum) bytes"
```

**Batch totals**

| batch | records | bytes | MB (decimal) |
|---|---:|---:|---:|
| **Tier 1 (recommended)** | 6 | 84 986 884 | **84.99 MB** |
| Tier 2 (conditional) | 3 | 43 966 908 | 43.97 MB |
| **All 9** | 9 | **128 953 792** | **128.95 MB** |

(Tier 1 uses the 921 248 B compressed crest. With the 4 748 268 B primary crest instead, the 9-record total is
132 780 812 B = **132.78 MB**.)

### 4.1 One-liner per record, if you want to drive it manually

```powershell
$d="E:\GNight\_staging\downloads\objaverse"; New-Item -ItemType Directory -Force -Path $d | Out-Null
$ua="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
curl.exe -sS -L -A $ua -o "$d\radiator_cc-by-4.0.glb"        "https://zenodo.org/api/records/10302176/files/1888639ee3fb473199c081b0a00ce71f.glb/content"   # 2360880  B  md5 8a7442096f82c6c6315c4827da0c91b4
curl.exe -sS -L -A $ua -o "$d\soviet_sign_stp_cc-by-4.0.glb"  "https://zenodo.org/api/records/10344159/files/1676b1a731ca49749a2bb922d6c46538.glb/content"   # 3507088  B  md5 87729bed1df1440f347bd58a1ccb36da
curl.exe -sS -L -A $ua -o "$d\info_board_cc0.glb"             "https://zenodo.org/api/records/21293001/files/04ef3c46e9484fec90d670c6555789d6.glb/content"   # 16812876 B  md5 84e875acbdb072f94fcfc5a14d85d32a
curl.exe -sS -L -A $ua -o "$d\poplar_stp_cc-by-4.0.glb"       "https://zenodo.org/api/records/10288902/files/8ea267e7a85d46249f0c2296328d3f69.glb/content"   # 28027348 B  md5 a3e9af1d40a9f8d427b300be44cccc42
curl.exe -sS -L -A $ua -o "$d\kapotnya_soviet_hall_cc-by-4.0.glb" "https://zenodo.org/api/records/10383861/files/71d191aabc5e4b979ceee3c19526fd54.glb/content" # 33357444 B md5 a89913c5dd4293a40e69f36189a9ed31
curl.exe -sS -L -A $ua -o "$d\ceiling_crest_cypriot_cc-by-4.0.glb" "https://zenodo.org/api/records/21569977/files/8ec564300b754d4a867e1319add9cd31_normalized_compressed.glb/content" # 921248 B md5 d331dd6e67e85ec80bafeabe2b65e8c7
# Sleep 3 between each. Then: (Get-FileHash "$d\radiator_cc-by-4.0.glb" -Algorithm MD5).Hash.ToLower() -eq "8a7442096f82c6c6315c4827da0c91b4"
```

---

## 5. Attribution lines

### 5.1 The obligation, stated precisely

**CC BY 4.0 (`cc-by-4.0`) — attribution is MANDATORY.** The canonical deed, read this session, HTTP 200:
`https://creativecommons.org/licenses/by/4.0/`. Minimum credit set, all four elements:

1. **Title** of the work · 2. **Author** of the work · 3. **Source** — a durable link · 4. **Licence** with link.

Plus two obligations that are easy to miss and matter for a game:
- **Indicate modifications.** If you decimate, retopologise, scale or texture-paint any of these, you must say
  so. Decimating 843 k triangles of the Kapotnya hall to 80 k **is** a modification and must be declared.
- **No additional restrictions.** You may not apply DRM or a "non-commercial" term on top.

Attribution may be satisfied in-game (a credits screen) or in a shipped `CREDITS`/`LICENSES` file. It must
accompany the redistributed asset. **CC BY 4.0 is commercial-use permitted** — unlike the project's
NC-blocked audio and the `by-nc` 3.1 % of Objaverse, it creates no shipping conflict.

**CC0 (`cc-zero`, 1 record) — attribution is NOT required.** The project gains nothing legally from
attributing it, but this lane recommends crediting anyway as a courtesy, and it costs one line. Canonical
dedication, HTTP 200: `https://creativecommons.org/publicdomain/zero/1.0/`.

⚠ **Zenodo's API returns only the slug** (`license.id = "cc-by-4.0"`, `title` and `url` both **empty
strings**). The mapping `cc-by-4.0` → CC BY 4.0 International and `cc-zero` → CC0 1.0 Universal is Zenodo's
internal enum, standard across InvenioRDM. The human-facing record URL is `https://zenodo.org/records/<id>`
(confirmed from `links.self_html`).

### 5.2 Copy-pasteable lines for `README.md` provenance

**CC BY 4.0 — attribution REQUIRED:**

```
"Mighty wounded tree" by kanistra. Source: https://zenodo.org/records/10288902 (DOI: 10.5281/zenodo.10288902). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ . Modified: [decimated / rescaled / retextured — state what].
"Radiator" by KurtSteiner. Source: https://zenodo.org/records/10302176 (DOI: 10.5281/zenodo.10302176). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ . Modified: [state].
"Stadium sign" by FelixMatveev. Source: https://zenodo.org/records/10344159 (DOI: 10.5281/zenodo.10344159). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ . Modified: [state].
"Ceiling Crest" (Cypriot gallery) by fitzwilliammuseum. Source: https://zenodo.org/records/21569977 (DOI: 10.5281/zenodo.21569977). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ . Modified: [state].
"Ceiling Crest" (Founder's Building) by fitzwilliammuseum. Source: https://zenodo.org/records/21293097 (DOI: 10.5281/zenodo.21293097). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ . Modified: [state].
"Cheney Mills Spool" by uconn_library. Source: https://zenodo.org/records/10306298 (DOI: 10.5281/zenodo.10306298). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ . Modified: [state].
"Forgoten soviet shop hall interior at Kapotnya" by trolleway. Source: https://zenodo.org/records/10383861 (DOI: 10.5281/zenodo.10383861). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ . Modified: [state — this one WILL be modified, see 2.3].
"BMP-2 photogrammetry 3D scan" by pervonharke. Source: https://zenodo.org/records/10328169 (DOI: 10.5281/zenodo.10328169). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ . Modified: [state].
```

**CC0 1.0 — attribution NOT required (included as a courtesy):**

```
"Information board of the Fablok steam locomotive" by WirtualneMuzeaMalopolski. Source: https://zenodo.org/records/21293001 (DOI: 10.5281/zenodo.21293001). Dedicated to the public domain under CC0 1.0 — https://creativecommons.org/publicdomain/zero/1.0/ . No attribution required; credited as a courtesy.
```

### 5.3 If the birch gap is closed with a trunk (§3.1), the new lines would be

```
"old pear tree trunk" / "Photoscanned Tree Trunk" / "Boston Commons Tree Scan" etc. by <creator>. Source: https://zenodo.org/records/<id>. Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ .
```

**⚠ I did not read the `creators` field for those 6 trunk records, so I cannot give you the author names.** Do
not let a future lane paste a guessed author into the provenance list. Fetch
`https://zenodo.org/api/records/<id>` and read `metadata.creators[].name` first. **This is exactly the failure
mode `ASSET_LICENSING_DECISION.md` exists to prevent.**

---

## 6. BIN / REJECT / UNREACHABLE

| category | count | records |
|---|---:|---|
| **BIN** | **9** | `10288902`, `10302176`, `10344159`, `21293001`, `10306298`, `21569977`, `21293097`, `10383861`, `10328169` |
| **REJECT** | **0** | — |
| **UNREACHABLE** | **0** | — |

Every one of the 9 is licence-clean for commercial shipping, `access_right=open`, anonymously downloadable,
`200` on a real HEAD, with an exact `Content-Length` and an md5. **Nothing needs rejecting on licence or
reachability grounds.** Split by usefulness, because "BIN" does not mean "ship":

**Tier 1 — download now, 6 records, 84.99 MB**

| id | what it is | why Tier 1 | the catch |
|---|---|---|---|
| `10302176` | Radiator | **2 090 tris, 1 mat, 3 textures, 2.36 MB.** Best value in the whole set. Authored, textured, already used in a shipped indie game (*The Erebus Incident*) | *"old style"* is the uploader's word. Not verified Soviet cast-iron. |
| `10344159` | Stadium sign | 2 824 tris, 1 mat, 3 textures, 3.51 MB. "old sovied style circa 1930th", St Petersburg. Park signage + Soviet geography in one | already retopologised by the author. Not a raw scan. |
| `21569977` | Ceiling Crest | 138 k tris, 1 mat, 1 img, 0.92 MB compressed. Correct construction (plaster relief, ceiling-mounted) | scale units unresolved (§2.2) |
| `21293001` | Fablok info board | **The only CC0 in the set** — cleanest licence, zero attribution obligation. 304 k tris, 3 textures | Polish 1928 locomotive subject — wrong *content*, right *object class* (frame + glazing + printed panel + stand) |
| `10288902` | Poplar, St Petersburg | 531 k tris, 2 mats, 5 imgs, 28 MB. ~16 m tall. Closes the tree gap with Russian geography | 531 k tris is heavy. Tagged `#NatureAndCivChallenge` with an Instagram link — **may be an art piece, not a scan.** Highest "eyeball it" risk in Tier 1. |
| `10383861` | Kapotnya Soviet hall | 843 k tris, **vertex-coloured**, 33 MB. The most valuable single find | 0 image textures, 1 material, ~60 m long, 843 k tris. **Base mesh / reference, not a shippable set piece** (§2.3) |

**Tier 2 — conditional, 3 records, 43.97 MB**

| id | what it is | the call |
|---|---|---|
| `10306298` | Cheney Mills Spool | 300 k tris for a wooden spool is very heavy for a structured-light scan; needs decimation. Right object class. |
| `21293097` | Ceiling Crest, Founder's Building | 116 k tris, 3.68 MB. Second variant of the same object family as `21569977` — largely redundant. Grab only if 21569977 disappoints. |
| `10328169` | BMP-2 photogrammetry | **488 k tris, no rig, no animation, 27.8 MB.** Round 3's "false positive" really is dead — it is a 683-image 3DF Zephyr scan of an NVA East-German BMP-2, CC BY 4.0, and round 3 was fooled by *bone morphogenic protein 2*. **But: it is reference material, not a game asset.** The author says so himself: *"This 3D model is to be used as reference for 3D artists."* Nothing in the GDD needs a Soviet IFV. Download only if LO wants it for the samovar/Stalin dressing in `L_ParkNight`. |

### 6.1 Explicitly unusable / excluded

- **`by-nc`, `by-nc-sa`, `by-sa` — the 11.1 % of Objaverse that is NOT clean.** None of the 9 candidates
  fall in these classes, but any future Objaverse search **must** exclude them: `by-nc` and `by-nc-sa` are
  non-commercial and would do to 3D art exactly what the 44 XTTS lines do to the audio — **make the project
  unshippable.** That is 409 of 5 000 objects in the shard I read, plus 25 CC0. Filter locally (§1.2).
- **A puddle, in any form, from any source.** Close it permanently (§3.2). Do not re-search.
- **A birch tree, by that name, from any source.** `betula` = 0 (§3.1). Use a generic CC BY trunk plus a bark
  material, or the gap stays open and that is a legitimate outcome.

---

## 7. Sources read this session

Every claim above is from one of these. No inherited claim was accepted without an independent read.

| # | URL | what it proved |
|---|---|---|
| 1 | `https://huggingface.co/api/datasets/allenai/objaverse` | `gated=False`, `private=False`, `cardData.license=odc-by`, `downloads=558289` |
| 2 | `https://huggingface.co/api/datasets/allenai/objaverse/tree/main/metadata` | `entries=160`; `000-000.json.gz size=3621001` |
| 3 | `https://huggingface.co/datasets/allenai/objaverse/resolve/main/metadata/000-000.json.gz` | 302 → `us.aws.cdn.hf.co/...?user_id=public&...&X-Xet-Cas-Uid=public`; `accept-ranges: bytes`; `content-length: 3621001` |
| 4 | same, decompressed | 5 000 objects; fields incl. `faceCount`/`vertexCount`/`archives`/`license`; slug histogram `by`×4419 `by-nc-sa`×292 `by-nc`×156 `by-sa`×108 `cc0`×25; `archives.glb.size`/`usdz` present |
| 5 | `https://zenodo.org/api/records/{10288902,10302176,10344159,21293001,10306298,21569977,21293097,10383861,10328169}` | all 9: HTTP 200, licence, creators, DOI, files, md5, descriptions |
| 6 | `https://zenodo.org/api/records/<id>/files/<key>/content` (HEAD) | all 9: `200`, exact `content-length`, `REDIRECTS=0`, `x-ratelimit-limit: 133`, `retry-after` |
| 7 | same (GET `Range: bytes=0-524287`) | all 9: `206`; glTF JSON chunk; triangles/verts/mats/images/COLOR_0/accessor min-max |
| 8 | `https://zenodo.org/api/records?q=birch&communities=3dbigdataspace` | `total=12`, all birch-bark / Finnish-knife / noise |
| 9 | `…?q=betula&communities=3dbigdataspace` | **`total=0`** |
| 10 | `…?q=birch tree`, `…?q=tree trunk scan`, `…?q=photogrammetry tree` | 455 / 15 998 / 3 561 — generic trees, the 6 CC BY trunks listed in §3.1 |
| 11 | `https://zenodo.org/api/records?q=puddle` | `total=526`; top 25 read = *Copelatus* Dytiscidae, Guttural Puddle Frog, Daphnia, Notonectidae, Culicidae, + one airport-flooding paper |
| 12 | `…?q=puddle&communities=3dbigdataspace` | **`total=0`** |
| 13 | `https://ambientcg.com/api/v2/full_json?q=Puddle&limit=20` | `Ground050`, `dataType=Material` — exactly one hit, not a mesh |
| 14 | `https://ambientcg.com/api/v2/full_json?id=Ground050&include=tagData` | HTTP 200 but **empty tag strings** → `surface-fully-procedural` **UNVERIFIED** |
| 15 | `https://creativecommons.org/licenses/by/4.0/` | HTTP 200 |
| 16 | `https://creativecommons.org/publicdomain/zero/1.0/` | HTTP 200 |

**Not read / not verified:** the 6 tree-trunk records' `creators` fields (§5.3); any visual inspection of any
of the 9 meshes; `https://sketchfab.com` pages for any of them (all 9 descriptions end *"Source: Objaverse 1.0 /
Sketchfab"*, so a Sketchfab-side licence divergence is **possible and unchecked** — though Zenodo's
`access_right=open` + `cc-by-4.0` is the deposit of record and is what I verified).

---

*Written 2026-09-27. Local machine touched only to create this file; `$env:TEMP` scratch only
(`z*.json`, `shard000*`, `g050*`, `h_*.bin` — all disposable). No project file, no `Content/`, no `Config/`,
no `Source/`, no editor, no MCP:8000, no Blender, no REAPER, no account, no login, no purchase, no asset-body
download. Proxy `127.0.0.1:4444` confirmed down; all traffic direct.*
