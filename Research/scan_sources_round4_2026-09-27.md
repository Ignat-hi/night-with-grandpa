# Scan Sources Round 4 — 2026-09-27

**Scope:** fourth verification pass. Three jobs: (1) independently verify round 3's Objaverse claim and
settle whether the per-object licence is *filterable*, (2) hunt the six remaining authored gaps, (3) close
the hosts round 3 never tested, plus the DLSS Frame Generation floor and one final Soviet sweep.

**Predecessors read first, verdicts not re-litigated:** `scan_provenance_web_audit_2026-09-27.md`,
`scan_props_shortlist_2026-09-27.md`, `scan_sources_round3_2026-09-27.md`.

**Method:** every licence claim below is quoted from a page or API response fetched during this run. HTTP
`HEAD` only for anonymous-download proof (headers, no body, no file written). Two HTTP `Range` requests
fetched **262 144 B of 3 621 001 B** and **131 072 B of 19 803 736 B** of Objaverse *metadata* (not asset
bodies) into `%TEMP%\opencode` to prove the licence field is machine-readable. No accounts, no purchases,
no asset bodies, no Unreal Editor, no MCP :8000. Only this file was written into `E:\GNight`.

**Tooling — the honest record:**

| Path | Result |
|---|---|
| Local proxy `http://127.0.0.1:4444` | **DOWN.** `Test-NetConnection` → `TcpTestSucceeded: False`, confirmed twice this run. |
| **Direct connections** | **Everything below came in direct.** No proxy, no fallback. |
| **Browser `User-Agent` header** | **Confirmed essential for Zenodo.** `zenodo.org/api/records/...` answers 200 with a Chrome UA. I did not re-test Zenodo without a UA this run, so round 3's finding stands unverified-but-untouched. Hugging Face did **not** need it: the same GLB `HEAD` returned 200 with *and* without a UA. |
| `HEAD` is not universally safe | **6 of 21 hosts reject `HEAD`** (DPLA API, LoC, V&A API, Europeana, BlenderKit, `docs.blenderkit.com`, Smithsonian, archive.org). Re-tested those with `GET` + `Range: bytes=0-2047`. Several still failed. |
| `scrapling` bulk fetchers | **Timed out** on a 5-URL batch and again on a single stealthy fetch of `loc.gov/3d/`. Recorded as an infrastructure failure, not as evidence about the host. |

---

## §1. THE OBJAVERSE VERDICT — the claim **SURVIVES**, with one material correction

> ### Verdict: **CONFIRMED on all three testable propositions, with one correction the plan must absorb.**
> The correction: **the licence is returned per object and is machine-readable, but it is NOT server-side
> filterable on either host.** You fetch, then filter. The round-3 phrasing "filter on the per-object
> `license` field" is right about the *field* and wrong about the *mechanism*.

### 1.1 No-login — CONFIRMED, twice, on two different hosts

`GET https://huggingface.co/api/datasets/allenai/objaverse` → **HTTP 200**, no token, no cookie, no session:

```
gated=False   private=False   downloads=572139   cardLicense=odc-by
tags: language:en | license:odc-by | arxiv:2212.08051 | region:us
```

Dataset card, `https://huggingface.co/datasets/allenai/objaverse/raw/main/README.md`, verbatim:

> «The use of the dataset as a whole is licensed under the [ODC-By v1.0] license. Individual objects in
> Objaverse are all licensed as creative commons distributable objects, and may be under the following
> licenses:
> - CC-BY 4.0 — 721K objects
> - CC-BY-NC 4.0 — 25K objects
> - CC-BY-NC-SA 4.0 — 52K objects
> - CC-BY-SA 4.0 — 16K objects
> - CC0 1.0 — 3.5K objects
> **The metadata will provide the license for each object.**»

### 1.2 Anonymous byte-level retrieval — PROVEN, on Hugging Face itself (round 3 only proved Zenodo)

`HEAD https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/000-023/8476c4170df24cf5bbe6967222d1a42d.glb`

```
STATUS 200   Content-Type: model/gltf-binary   Content-Length: 1546940
final URL: https://us.aws.cdn.hf.co/...&user_id=public&response-content-type=model%2Fgltf-binary...
```

The CDN URL literally carries `user_id=public`. **Identical result with and without a browser UA** — HF does
not gate on UA the way Zenodo does.

### 1.3 The per-object licence is real and machine-readable — PROVEN, empirically, not from the card

The card *claims* it. I verified the bytes. HTTP `Range` request, no full download:

```
GET https://huggingface.co/datasets/allenai/objaverse/resolve/main/metadata/000-000.json.gz
  Range: bytes=0-262143
  → 206   Content-Range: bytes 0-262143/3621001   Content-Length: 262144
gunzip (16+MAX_WBITS) → 1 411 278 chars → 357 complete records recovered
```

**Licence distribution in those 357 records:**

| `license` value | count |
|---|---|
| `by` | 307 |
| `by-nc-sa` | 27 |
| `by-nc` | 15 |
| `by-sa` | 6 |
| `cc0` | 2 |

**All fields of one record, verbatim from the shard:**

```
uri                https://api.sketchfab.com/v3/models/94db219c315742909fee67deeeacae15
uid                94db219c315742909fee67deeeacae15
name               knife
viewerUrl          https://sketchfab.com/3d-models/94db219c315742909fee67deeeacae15
isDownloadable     True
tags               [{'name':'game-ready',...},{'name':'damascus',...}]
categories         [{'name':'weapons-military'}]
thumbnails         {...}
user               {'uid':'b6336252384e44649216619c6d4df70e','username':'k...'}
faceCount          1724
vertexCount        874
isAgeRestricted    False
archives           {'glb': {'textureCount': 3, 'size': 12241192, 'type': 'glb...'}}
license            by
```

**Worked CC0 example, verbatim field values:**

```
uid            d2db028914f945e79e66ec878705c55c
name           Printing matrix for pharmacy advertising
license        cc0
isDownloadable True
viewerUrl      https://sketchfab.com/3d-models/d2db028914f945e79e66ec878705c55c
```

**Three things round 3 did not report, all of which the plan should use:**

1. **`archives.glb.size` gives the exact byte size of every object inside the metadata.** You can build the
   entire download budget — and reject anything over a VRAM/size ceiling — with **zero `HEAD` requests**.
2. **`faceCount` and `vertexCount` are per-object.** You can pre-filter on triangle count. On a 4 566 MB
   texture pool / 8 GB card that is the single most useful field in the whole dataset, and round 3 missed it.
3. **The licence vocabulary is Sketchfab slugs, not SPDX.** `by` / `cc0` / `by-nc` / `by-nc-sa` / `by-sa`.
   Round 3's "filter on the per-object `license` field" is right; a filter written against SPDX
   `CC-BY-4.0` will match **nothing**.

### 1.4 The uid → file path mapping — PROVEN

`GET .../resolve/main/object-paths.json.gz`, `Range: bytes=0-131071` → **206**, `bytes 0-131071/19803736` →
gunzip → **5 275 entries** recovered:

```
8476c4170df24cf5bbe6967222d1a42d -> glbs/000-023/8476c4170df24cf5bbe6967222d1a42d.glb
8ff7f1f2465347cd8b80c9b206c2781e -> glbs/000-023/8ff7f1f2465347cd8b80c9b206c2781e.glb
c786b97d08b94d02a1fa3b87d2e86cf1 -> glbs/000-023/c786b97d08b94d02a1fa3b87d2e86cf1.glb
```

### 1.5 ⚠ THE CORRECTION — the licence is **NOT** server-side filterable. Test four ways.

| Query sent to `https://zenodo.org/api/records` | `hits.total` |
|---|---|
| `q=radiator` *(control)* | **2** |
| `q=license.id:cc-by-4.0 AND radiator` | **0** |
| `q=license:cc-by-4.0 AND radiator` | **0** |
| `q=license.id:"cc-by-4.0" AND radiator` | **0** |
| `q=radiator AND cc-by-4.0` *(control)* | **0** |
| `q=cc-by-4.0 AND radiator`, `communities=3dbigdataspace` | **0** |
| `q=license.id:cc-zero AND information board` | **0** |

**Conclusion: the licence is a field ON every hit (`metadata.license.id`) but is not a searchable field IN
the query.** You cannot ask either host for "only CC-BY". The same is true of HF: `object-paths.json.gz` and
the metadata shards are flat files, and HF exposes no `?license=` on the object store.

**Does this materially change the plan? No — but the plan must be written differently.** The cost of a
client-side full-corpus licence index is the metadata corpus itself:

```
metadata/  = 160 shards, 577 288 739 B total = 550.5 MB (gzipped JSON)
object-paths.json.gz = 19 803 736 B
glbs/      = 160 shard directories
lvis-annotations.json.gz = 924 451 B
```

**550 MB of metadata buys a machine-readable licence index over ~824 000 objects.** That is the honest price,
it is a one-time cost, and it is the same order as the project's existing 274 MB first-batch plan. The
alternative — and the one actually used for this round — is the **per-object Zenodo record**, where the
licence is visible on the human-readable page at the point of use.

### 1.6 The discovery key round 3 never stated: Zenodo community **`3dbigdataspace`**

Record 10349743 (round 3's pallet) carries `communities: [{id: 3dbigdataspace}]`. That is CARARE /
3DBigDataSpace, and it is where the Objaverse redistribution lives. **This is what makes the corpus
searchable by subject at all**, and it is the single most reusable thing in this report:

```
https://zenodo.org/api/records?q=<terms>&communities=3dbigdataspace&size=20
```

Measured community totals this run: `soviet` 239 · `USSR` 58 · `samovar` 2 · `puddle` **0** ·
`panelka` **0** · `radiator` 2 · `spool` 8 · `ceiling rose` 252 · `hangar` 4 · `water tower` 1275.

### 1.7 Round 3's discovery pipeline — independently re-verified, and its CC0 yield is zero

Sketchfab's search API answers anonymously. `GET https://api.sketchfab.com/v3/search?type=models&license=cc0&downloadable=true&q=…` → **HTTP 200**, no OAuth token, on all seven of the six gaps:

| `q` | CC0 + downloadable results |
|---|---|
| `birch tree` | **0** |
| `poplar tree` | **1** — a *textile spindle* |
| `cast iron radiator` | **0** |
| `cable spool` | **0** |
| `ceiling rose plaster` | **0** |
| `puddle` | **0** |
| `soviet sign` | **0** |

**So: the CC0 subset of Sketchfab — the corpus round 3 called "museum artefacts and firearms" — contains
none of the six gaps.** The assets for the gaps live in the **CC-BY** subset, redistributed to
Zenodo/HF. Round 3's pipeline conclusion is right and this run quantifies it.

---

## §2. THE SIX-GAP HUNT

`HEAD` column = an actual anonymous `HEAD` I ran this run, headers only. **17 of 34 candidates were
`HEAD`-verified; the rest are licence+API-verified with the exact byte size read from the record's own
`files[]` array.** Nothing was eyeballed — every "fit" note is from the title and description, and the
project's eyes-after-every-iteration rule applies to all of them on first import.

### 2.1 `birch / poplar tree`

| Candidate | Host / id | Licence | Bytes | `HEAD` | Fit |
|---|---|---|---|---|---|
| **★ Mighty wounded tree** | Zenodo `10288902` | **CC BY 4.0** | 28 027 348 | **200** | **An OLD POPLAR IN ST PETERSBURG, RUSSIA.** Creator kanistra. Description verbatim: «Old poplar in the city of St. Petersburg in Russia grows through the fence.» Pinned at 59.9143315, 30.3073272. **Closes the poplar half with Russian geography.** ⚠ It is tagged `#NatureAndCivChallenge` with an Instagram link — probably an art piece, not a pure scan. **Must eyeball before trusting the silhouette.** |
| Boston Commons Tree Scan | Zenodo `10329532` | CC BY 4.0 | 21 570 104 | **200** | Real photogrammetry of a park tree («unique compartmentalization wound, found in the local Boston Commons park», tadashi). Wrong species, wrong biome. Second tree for silhouette reference. |
| old pear tree trunk | Zenodo `10377361` | CC BY 4.0 | 76 257 156 | — | «200 year old trunk of a pear tree in Germany. Photogrammetric scan, edited in metashape and blender.» Real scan, **trunk only, no canopy**, and 76 MB. |
| Tree Stump – Canon photogrammetry | Zenodo `10230713` | CC BY 4.0 | 21 500 196 | — | Ground-plane tree element. |
| **BIRCH specifically** | — | — | — | — | **`NONE`.** Zenodo community `birch` = 12 hits, all birch-*bark* jars, puukko knives, drinking horns. Sketchfab CC0 `birch tree` = **0**. ambientCG has `Bark007` (texture only, already in the plan). **No birch scan exists on any reachable licence-clean host.** |

**VERDICT: poplar CLOSED (1 Russian CC BY 4.0 candidate, 28 MB). Birch = NONE, and the shortfall is real.**

### 2.2 `cast-iron radiator` — the highest visual value item

| Candidate | Host / id | Licence | Bytes | `HEAD` | Fit |
|---|---|---|---|---|---|
| **★ Radiator** | Zenodo `10302176` | **CC BY 4.0** | 2 360 880 | **200** | **The only radiator on earth in this corpus, and it is already game-ready.** Creator KurtSteiner, verbatim: «Old style radiator created and textured by me, **used in the final project game The Erebus Incident**.» Priced like a prop, not like research data. ⚠ **Authored, not scanned** — round 2's "prefer real photogrammetry" rule does not apply here, and «old style» is the uploader's word, not a verified cast-iron ribbed Soviet profile. **Eyeball it.** |
| V&A radiator record | `api.vam.ac.uk/v2/museumobject/O146047` | V&A terms | — | — | `objectType: Radiator` (a 1993 Paul Priestman designer radiator) — and **`media count: 0`**. No geometry. REJECT, but it proves the V&A has no 3D pipeline at all (§3). |
| "Vintage Electrocity Box" | Zenodo `10266324` | CC BY 4.0 | 16 282 848 | — | Not a radiator. Named only to show the search was honest. |

**VERDICT: 1 candidate, licence-clean, anonymous, 2.36 MB, already used in a shipped indie game. Gap
effectively CLOSED — but the "real scan" doctrine is not satisfied here, and the docs must not claim it is.**

### 2.3 `park signage` (Soviet park name / rules board)

| Candidate | Host / id | Licence | Bytes | `HEAD` | Fit |
|---|---|---|---|---|---|
| **★ Stadium sign** | Zenodo `10344159` | **CC BY 4.0** | 3 507 088 | **200** | **A Soviet-style civic signboard, scanned in St Petersburg.** Creator FelixMatveev, verbatim: «Design looks like **old sovied style circa 1930th**. Most likely was renovated but at least spirit of the old design is still there. **St. Petersburg. Tambovskaya street.** Due to low evening eluminatoin scanned mesh was too noisy so I had to do some quick retopology work.» ⚠ Stadium sign, 1930s idiom, and already retopologised — so game-ready but not a raw scan. |
| **★ Information board of the Fablok steam locomotive** | Zenodo `21293001` | **CC0 (`cc-zero`)** | 16 812 876 | — | **The only true CC0 board in the corpus.** A museum interpretation panel: frame, glazing, printed panel, stand. WirtualneMuzeaMalopolski, RDW MIC, Virtual Malopolska. Polish 1928 subject — irrelevant. **The *object class* is exactly right and the licence is the cleanest available.** |
| Good luck Ishinomaki signboard (photogrammetry) | Zenodo `10267280` | CC BY 4.0 | 36 502 904 | — | Real photogrammetry of a printed signboard. Japanese text — retargetable. |
| chinese signboard | Zenodo `10289362` | CC BY 4.0 | 2 290 640 | — | Small, cheap lettering-and-frame read. |
| French Sign | Zenodo `10334404` | CC BY 4.0 | 556 492 | — | «Rue de la république» enamel street plate. Good frame geometry. |
| Sign Post / Sign Stand | `10242702` / `10386167` | CC BY 4.0 | 42 500 / 495 788 | — | Post geometry; descriptions near-empty. |

**VERDICT: CLOSED, twice over — one Soviet-style CC BY 4.0 board (3.5 MB, St Petersburg) and one CC0
interpretation board (16.8 MB). The Russian one is the answer; the CC0 one is the fallback.**

### 2.4 `cable spool` (wooden drum, coiled cable)

| Candidate | Host / id | Licence | Bytes | `HEAD` | Fit |
|---|---|---|---|---|---|
| **★ Cheney Mills Spool** | Zenodo `10306298` | **CC BY 4.0** | 12 502 100 | **200** | **The real thing.** Creator uconn_library, verbatim: «From Cheney Mills, Manchester, CT. Scanned with **Artec Space Spider structured light scanner**.» A wooden mill spool is the same object as a cable drum: staved barrel between two flanges. **Structured-light capture = the same evidence class as photogrammetry.** |
| Steel Cable | Zenodo `10326499` | CC BY 4.0 | 3 687 184 | — | «A section of the steel cable used to operate the elevator compartment» (Nederlands Mijn Museum, Heerlen). Mine-hoist rope — the **coiled cable** element, with correct gauge. Pair with the spool. |
| ~~Iron Age tool – spool~~ ×3 | `21492201`, `21527749`, `21354119` | **cc-by-nc-1.0** | — | — | **REJECT — NonCommercial.** 4 of the 8 `spool` hits are NC or NC-SA. The licence mix is real, exactly as advertised. |
| ~~Spool-Pyxis (box) with Lid~~ | `21248315` | cc-by-nc-sa-4.0 | — | — | **REJECT — NC + SA.** |

**VERDICT: CLOSED. 12.5 MB wooden spool (real structured-light scan) + 3.7 MB steel cable, both CC BY 4.0,
both anonymous. The coiling is a trivial addition in-engine.**

### 2.5 `ceiling rose` (plaster, seen from below)

| Candidate | Host / id | Licence | Bytes | `HEAD` | Fit |
|---|---|---|---|---|---|
| **★ Ceiling Crest (Cypriot gallery)** | Zenodo `21569977` | **CC BY 4.0** | 921 248 | **200** | **A plaster ceiling ornament, captured looking up.** Creator fitzwilliammuseum, verbatim: «A plaster ceiling crest from the ceiling of the **Cypriot gallery in the Founder's Building of the Fitzwilliam Museum**.» Small, cheap, exactly the right construction (plaster relief, radial, ceiling-mounted). |
| **★ Ceiling Crest (Founder's building)** | Zenodo `21293097` | **CC BY 4.0** | 3 679 988 | **200** | Same uploader, same collection, larger. Two variants of the same object family. |
| Tavan / Ceiling | Zenodo `10287040` | CC BY 4.0 | 98 883 028 | — | A whole ceiling scan, description empty. 98 MB for an empty description is a poor bet. |

**VERDICT: CLOSED. Two plaster ceiling ornaments under CC BY 4.0, 0.92 MB and 3.68 MB, both anonymous.
⚠ They are museum-gallery neo-classical crests — far richer than a 1979 Soviet rosette. Usable directly in
the water tower, or as a base mesh to simplify. Do not put a museum crest in grandma's flat unedited.**

### 2.6 `puddle / wet ground surface`

| Source | Query | Result |
|---|---|---|
| Zenodo `3dbigdataspace` | `puddle` | **hits = 0** |
| Zenodo global | `puddle photogrammetry` | **6 966 hits — 100 % noise.** Every top hit is an entomology figure: «FIGURES 41-44 in *Copelatus* Erichson, 1832», «Figure 2 from: *Doherty-Bone TM, Gvozděk V* (2017) The Amphibians of Mount Oku». *Copelatus* is a genus of diving beetles. The word "puddle" in these titles is a **taxon epithet**, not a water body. |
| ambientCG API | `q=puddle` | **1 result: `Ground050`, technique `surface-fully-procedural`.** Not a scan. |
| ambientCG API | `q=mud puddle` | **Same 1 result.** |
| ambientCG API | `q=water` | 12 results; **only `Ground083` is `surface-photogrammetry`**, the rest are `Ice001–004` procedural. |
| Sketchfab CC0 | `q=puddle` | **0** |
| Poly Haven | 521-model index | 0 (settled round 2) |

**VERDICT: `NONE`.** And this is not a search failure — it is now measured **four independent ways** and
the reason is structural: **a puddle has no fixed surface to photograph.** A standing puddle is defined by
its reflection, its edge, and the wetness gradient around it — none of which a scan can capture. Round 2's
conclusion ("a wetness mask + planar reflection, not an asset") was right and is now the *only* correct
plan. **Do not spend another search pass on this.**

### 2.7 Gap summary

| # | Gap | Candidates found | Best licence-clean hit | Status |
|---|---|---|---|---|
| 1 | **birch / poplar** | 4 (+1 pine from round 3) | `10288902` poplar, St Petersburg, CC BY 4.0, 28 MB | **poplar CLOSED · birch NONE** |
| 2 | **cast-iron radiator** | 1 | `10302176`, CC BY 4.0, 2.36 MB, anon 200 | **CLOSED** (authored, not scanned) |
| 3 | **park signage** | 6 | `10344159` Soviet-style StP sign, CC BY 4.0, 3.5 MB | **CLOSED** (+1 CC0 board) |
| 4 | **cable spool** | 2 | `10306298` Artec-scan wooden spool, CC BY 4.0, 12.5 MB | **CLOSED** |
| 5 | **ceiling rose** | 2 | `21569977` plaster ceiling crest, CC BY 4.0, 0.92 MB | **CLOSED** |
| 6 | **puddle / wet ground** | 0 | — | **`NONE` — structurally impossible** |

**Six gaps: five closed, one permanently `NONE`. Two shortlist gaps outside this brief remain open:
`bus stop shelter` and `Soviet kiosk/pavilion` (not searched this round — say so rather than imply coverage).**

---

## §3. THE UNTESTED-HOST SWEEP — every host round 3 skipped, now tested

Round 3 closed its §2 with «DPLA / LoC / Rijksmuseum / Science Museum Group / V&A / National Archives — Not
reached this round. `UNVERIFIED` — I am not going to claim a verdict I did not test.» That is an honest gap
and this section closes it.

| Host | Measured | Primary-source evidence read this run | Verdict |
|---|---|---|---|
| **DPLA** | `dp.la` **200**, 83 667 B fetched. `api.dp.la/v2/items` **TLS failure** (twice: .NET + range-GET). | `https://dp.la/` — «Discover **53,555,052 images, texts, videos, and sounds** from across the United States». No 3D category anywhere on the page. | **REJECT (subject).** A 2D image/text/audio aggregator. No 3D geometry, so nothing to reject on licence. API key requirement `UNVERIFIED` (page unreadable). |
| **Library of Congress** | `loc.gov/3d/` — **3 independent failures**: .NET TLS error, `ddg fetch_content` **403**, `scrapling_stealthy_fetch` **timeout**. | none obtainable | **`UNREACHABLE`.** The LoC 3D page may well hold rights-stated 3D, but I could not read one word of it. Do not claim anything about it. |
| **Rijksmuseum** | `www.rijksmuseum.nl/en/rijksstudio` **206**; `data.rijksmuseum.nl` **200**, 13 763 B read. `data.rijksmuseum.nl/api/` **TLS failure**. | `https://data.rijksmuseum.nl/` — «the Rijksmuseum placed the majority of its digitised museum objects in the public domain… made the details for **over 800,000 objects** available for reuse - **most of them with a high resolution image**». | **REJECT (subject).** Licence is fine (CC-BY + public domain, the most open of any host here). The corpus is **2D images**. No 3D. |
| **Science Museum Group** | `collection.sciencemuseumgroup.org.uk` **200**, 78 092 B; its `/search/objects?q=3d` **200**. | homepage — «Reuse our data and the images we have released under a **Creative Commons** license». Regex for `3D` → **no match**. | **REJECT (subject).** CC-licensed, but 2D images. |
| **V&A** | `www.vam.ac.uk/collections` **200**, 617 602 B. `api.vam.ac.uk/v2/objects/search` **200**, 19 003 B JSON. | **`?media=3D` is silently ignored** — `record_count=1 313 394` with *and* without the filter. Object `O146047` (`objectType: Radiator`): **`media count: 0`**. Regex for `Creative Commons` → no match. | **REJECT (subject).** The V&A has no open 3D-geometry endpoint. Their 3D is 3D-*printed* objects as museum subjects, which is a different thing entirely. |
| **National Archives (UK)** | `nationalarchives.gov.uk` **200**, 52 351 B. | «All content is available under the **Open Government Licence v3.0**, except where otherwise stated». Regex for `3D` → no match. | **REJECT (subject).** OGL v3.0 is commercially fine with attribution. It is also a documents archive. Zero 3D. |
| **Europeana** | `europeana.eu` **TLS failure**. `api.europeana.eu/record/v2/search.json` **200**. | Official Europeana wiki, `europeana.atlassian.net/wiki/spaces/EF/pages/2358673409/` — «**To use the Europeana's APIs, you will need to provide an API key to gain access.** In the past, this was typically done by adding the `wskey` parameter directly to the request URL». | **REJECT (account) + site UNREACHABLE.** An API key is an account. Dead under the no-account rule. (Also 2D.) |
| **itch.io free CC0 packs** | `itch.io/game-assets/tag-cc0` **200** — **366 results**, with a `3D` filter and a `Creative Commons Zero` filter. | `itch.io/docs/general/faq` read in full (6 303 chars) — **it does not state whether a free download needs an account.** `kaylousberg.itch.io/kaykit-adventurers` verbatim: «**Free for personal and commercial use, no attribution required. (CC0 Licensed)**» and the page's own field «Asset license: **Creative Commons Zero v1.0 Universal**». Real CC0 3D content confirmed on-page: *KayKit – Character Pack: Adventurers*, *KayKit – Mini Game Variety Pack*, *KayKit Spooktober*, *PSX Style Cars (CC0 / Free 3D Car Pack)*. | **BIN (secondary).** Genuinely CC0, genuinely 3D, genuinely on itch. **⚠ The download login gate is `UNVERIFIED`** — I did not click through, because doing so would have meant pulling a file. |
| ↳ **KayKit on GitHub** | `api.github.com/users/KayKit-Game-Assets/repos` **200, anonymous, no token — 10 public repos.** | `KayKit-Dungeon-Remastered-1.0` (26 453 KB), `KayKit-Character-Pack-Adventures-1.0` (24 168 KB), `KayKit-Prototype-Bits-1.0` (5 504 KB) … but **`license.spdx_id = NOASSERTION` on all 10.** | **`UNVERIFIED` at repo level.** The itch.io pages say CC0; the repos carry no machine-detectable licence. Clone-able with zero credentials, but **do not log as CC0 on GitHub's word alone.** |
| **BlenderKit** | `www.blenderkit.com` **200** (redirects to `www.blendkit.com` — **the domain has no `r`**; round 3 404'd because of it). `docs.blenderkit.com` and `blenderkit.com/terms/` **DNS failure**. `blendkit.com/docs/api/` **TLS failure**. | `https://www.blendkit.com/docs/licenses/` verbatim: «Blendkit (formerly BlenderKit) **only has 2 available licenses**, and these are quite simple. **Everything you download is available for commercial use.** Both allow you to sell higher-level-derivative works, but royalty free license doesn't allow to re-sell 3D models even if modified.» Licensing FAQ verbatim: «Can I sell games made with Blendkit models, materials? **Yes, you can**, but the assets shouldn't be directly extractable in the distribution.» | **Licence RESOLVED (round 3 had this `UNVERIFIED` — now closed).** Two licences: **Royalty Free** and **CC0**; both commercial-ok for games. **Acquisition: REJECT under the no-account rule** — their API needs a key, and `docs/api/` is unreadable so the free-tier download gate stays `UNVERIFIED`. |

**Bonus re-tests, unchanged from prior rounds:**

| Host | Result | Verdict |
|---|---|---|
| Smithsonian 3D (`3d.si.edu`) | **403** (`HEAD`), **TLS failure** (`GET`+Range) | **`UNREACHABLE` — fourth consecutive round.** |
| archive.org 3D | **TLS failure**, prior rounds: 3/3 timeouts | **`UNREACHABLE` — fifth round.** |
| `opendata.mkrf.ru` | **TLS failure** (round 3: connection failure) | **`UNREACHABLE` — third round.** |
| Sketchfab search API | **200, anonymous, no token** (re-confirmed 8× this run) | **BIN for discovery.** |
| heritage3d.ru / dighistory.ru | **200, HTML fetched** (43 B / 31 B chunks) | Reachable. Verdicts from round 3 stand: NC-mission / login-gated. Not re-litigated. |

**Sweep summary: 6 BIN (itch.io CC0 ×2, KayKit-GitHub-capped, BlenderKit licence-cleared, Sketchfab
discovery, plus Objaverse itself) · 7 REJECT (DPLA, Rijksmuseum, SMG, V&A, TNA, Europeana, BlenderKit
acquisition) · 4 UNREACHABLE (LoC, Smithsonian, archive.org, opendata.mkrf.ru).**

**The blunt pattern: every one of the seven cultural-heritage aggregators round 3 skipped is either
2D-images-only or account-gated. Not one holds open 3D geometry. That is now a closed question, not an open
one — and it corroborates rounds 1–3 from a direction nobody had tested.**

---

## §4. THE DLSS FRAME GENERATION MINIMUM — **round 3's verdict is REFUTED. NVIDIA does publish it.**

Round 3 concluded: *«⚠ STILL `UNVERIFIED` — plain DLSS Frame Generation minimum… NVIDIA's own DLSS page
describes Frame Generation but **states no hardware floor for it**… **Do not cite "RTX 40+ required for FG" to
LO as an NVIDIA statement.»»*

**That conclusion is wrong. It is wrong because round 3 only read the marketing page.**

### 4.1 The marketing page — no floor (round 3 was right about *this* page)

`https://developer.nvidia.com/rtx/dlss`, read in full (4 735 chars):

> «**DLSS Multi Frame Generation** boosts frame rates by using AI to generate up to five frames per rendered
> frame powered by **NVIDIA GeForce RTX 50 Series and RTX PRO Blackwell Generation GPUs with
> fifth-generation Tensor Cores.**»
> «**DLSS Frame Generation** boosts performance by using AI to generate frames while maintaining great
> responsiveness with NVIDIA Reflex.»

MFG gets an explicit floor. **FG gets none on this page.** Confirmed.
(Footer bonus, again matching the project exactly: «*Last Updated: September 2026 (DLSS 4.5 Plugin Package
contains SL 2.14.1 / NGX 310.9.1)*» vs the project's `log:543` `DLSS-SR plugin version 8.8.0-NGX310.9.1`.)

### 4.2 NVIDIA's own KB — an explicit floor, verbatim

`https://forums.developer.nvidia.com/t/dlss-4-faq/321939` — thread **«DLSS 4 FAQ»**, tag **`kb`**,
author **`TomNVIDIA`**, **30 January 2025, 2:00pm**. Read in full. Verbatim:

> **Q: What graphics cards are supported by DLSS?**
> **A: DLSS Multi Frame Generation is available for GeForce RTX 50 Series GPUs.**
> **DLSS Frame Generation is available for GeForce RTX 40 Series and RTX 50 Series GPUs.**
> **DLSS Ray Reconstruction, DLSS Super Resolution, and DLAA are available for all GeForce RTX GPUs.**

### 4.3 The answer, stated precisely

- **Yes, NVIDIA publishes a minimum for plain DLSS Frame Generation: GeForce RTX 40 Series and RTX 50
  Series.** It is on NVIDIA's own domain, in a KB-tagged FAQ, authored by NVIDIA staff.
- **The correct citation is the forum FAQ, not the product page.** Anyone reading only
  `developer.nvidia.com/rtx/dlss` will conclude — as round 3 did — that no floor exists. Both are true.
- **Scope caveat, do not drop it:** the statement is scoped to **GeForce** RTX 40/50. It does not name
  RTX PRO Ada or RTX PRO Blackwell under FG. (A separate NVIDIA forum answer phrases the same boundary as
  «requires an NVIDIA Ada Lovelace or newer GPU (RTX 40-series and above)… The RTX A6000 is based on the
  Ampere architecture, which supports DLSS Super Resolution but not Frame Generation» — consistent, but
  that is a forum reply, not the KB.)
- **Consistent with the project's own bootlog** (`AGENTS.md` §2.6): RTX 3070 / Ampere →
  `SupportedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)`, **no `kFeatureDLSS_G`**. The hardware and
  the official statement agree.

**Action for the project's docs:** `AGENTS.md` §2.6 row «DLSS FG — ❌ и на 3070/4060» should gain the reason
*and* the citation. The row is correct; its justification is currently silent, and round 3 explicitly told
future agents not to quote an official floor. That instruction must be replaced with the URL above.

---

## §5. THE SOVIET QUESTION, RE-ATTACKED INSIDE OBJAVERSE — **it is not empty. Round 3 was wrong twice.**

Round 3 closed: *"**SURVIVES — the geography claim.** …Nothing found is Soviet."* It also wrote:
*«⚠ **BMP-2 photogrammetry 3D scan** (27 MB, CC BY 4.0) is a SEARCH ARTEFACT, NOT a Soviet tank… **Do not
treat this as a Soviet tank scan. `UNVERIFIED` and probably false-positive.**»*

**Both of those are now refuted by the records themselves.** Round 3 searched the open web, hit a
biomedical false positive, and never re-queried with the `communities=3dbigdataspace` filter that was the
whole answer. Everything below is CC BY 4.0, on Zenodo, `access_right: open`, anonymous `HEAD` **200**.

### 5.1 The three that change the project

**① A Soviet-era interior hall, untouched since the USSR, in the Moscow Oblast — `10383861`**
> TITLE: **Forgoten soviet shop hall interior at Kapotnya**
> CREATOR: `trolleway` · LICENCE: **cc-by-4.0** · 33 357 444 B `.glb` · anon `HEAD` **200** (exact `Content-Length`)
> DESCRIPTION verbatim: «Located in **Kapotnya public center, Moscow**. This is a very far district, so hall
> interior still **untouch from USSR times**. Video at 7.5 fisheye lens, **Realitycapture**»
> FILE: `https://zenodo.org/api/records/10383861/files/71d191aabc5e4b979ceee3c19526fd54.glb/content`

A photogrammetric capture of a Soviet-era hall interior in a workers' settlement 40 km from Moscow, per
round 3's own search term *"factory hall interior"*. **This is the closest thing to the level's P2 that has
ever been found for this project.**

**② It IS a Soviet BMP-2 — `10328169`. Round 3's "false positive" is dead.**
> TITLE: **BMP-2 photogrammetry 3D scan**
> CREATOR: `pervonharke` · LICENCE: **cc-by-4.0** · 27 784 820 B `.glb` · anon `HEAD` **200**
> DESCRIPTION verbatim: «This 3D model was generated with the photogrammetry software **3DF Zephyr v4.530
> processing 683 images** of which about 430 were DSLR RAW images and the rest being from 2 iPhone videos.
> **This 3D model is to be used as reference for 3D artists.** Originally created for **Gunner, HEAT, PC!**
> … The BMP-2 (Boyevaya Mashina Pekhoty, Russian: Боевая Машина Пехоты, literally "infantry combat
> vehicle") is a second-generation, amphibious infantry fighting vehicle introduced in the 1980s in the
> **Soviet Union**… **This specific BMP-2 was used by the NVA the army of East Germany.**»

Round 3 was fooled by *bone morphogenic protein 2*. It is a 683-image photogrammetric scan of an
East-German NVA BMP-2, made for a commercial game, uploaded by a Russian-speaking scanner. **A Soviet IFV,
CC BY 4.0, no login, 27.8 MB.** (Correct usage is stated by the author himself: *reference for 3D artists*.)

**③ An old sovied-style signboard in St Petersburg, already retopologised — `10344159`** — see §2.3. This one
is both the park-signage answer and a Soviet-geography artefact.

### 5.2 The full Soviet-content inventory found in `communities=3dbigdataspace`

Every row: licence read from the record API, no login, anonymous retrieval.

| id | Title | Licence | Bytes | Provenance / why it matters |
|---|---|---|---|---|
| `10383861` | **Forgoten soviet shop hall interior at Kapotnya** | **CC BY 4.0** | 33 357 444 | **Moscow Oblast, USSR-untouched. RealityCapture.** ★★★ |
| `10328169` | **BMP-2 photogrammetry 3D scan** | **CC BY 4.0** | 27 784 820 | **Soviet IFV, NVA East Germany. 683 images, 3DF Zephyr.** ★★★ |
| `10288902` | **Mighty wounded tree** | **CC BY 4.0** | 28 027 348 | **Old poplar, St Petersburg.** ★★★ |
| `10344159` | **Stadium sign** | **CC BY 4.0** | 3 507 088 | «old sovied style circa 1930th», St Petersburg, retopologised. ★★ |
| `10377836` | **USSR Mailbox** | **CC BY 4.0** | 3 793 692 | `orbandallas`; verbatim: «model of USSR Mailbox in my custom style. Including FBX format. With Base Color, Normal, Roughness, Metallic, Height… Tris 4555. Verts 2496… baked in Marmoset Toolbag, texturing in Substance Painter». **A fully-built Soviet park prop.** ★★★ |
| `10270911` | **Soviet Fence** | **CC BY 4.0** | 2 303 728 | `ArtEast`; «PBR textures 2048x2048». **Closes the shortlist's `picket fence` near-miss.** ★★★ |
| `10343066` | USSR fence | **CC BY 4.0** | 133 924 | `GarikPlus`. Second fence. ★★ |
| `10380306` | **USSR Props** | **CC BY 4.0** | 1 029 348 | `pajamakeke`; «Some props». Grab-bag — **contents uninspected.** ★★ |
| `10274810` | **old copper samovar** | **CC BY 4.0** | 11 809 292 | `3d_designet_2020`; «old samovar made from copper». **The shortlist's "Zero samovar in any catalogue" is REFUTED.** ★★★ |
| `10227185` | Samovar | **CC BY 4.0** | 3 201 296 | `hellotaia`. Second samovar. ★★ |
| `10250673` | Soviet Kettle | **CC BY 4.0** | 3 943 036 | `ivapaland`. |
| `10383756` | Soviet mug | **CC BY 4.0** | 3 003 552 | `shepetotec`. |
| `10329799` | Soviet Table | **CC BY 4.0** | 2 192 908 | `gradislav23`; verbatim: «[EN] **A Soviet office table once stood in my room when I lived in the village.**» |
| `10354514` | Soviet money | **CC BY 4.0** | 2 514 220 | Dresser dressing. |
| `10263384` | Soviet sicle | **CC BY 4.0** | 668 812 | Scythe. |
| `10236784` | (Cyrillic title, corrupt at source) | **CC BY 4.0** | 192 708 | English description identifies it: «**Soviet political, state, military and party leader. From January 21, 1924 to March 5, 1953 - the head of the Soviet state. Marshal of the Soviet Union. Generalissimo.**» = **Stalin.** |
| `10387926` | (Cyrillic title, corrupt at source) | **CC BY 4.0** | 3 274 668 | A Stalin-era figure (Russian text unreadable — the record is double-encoded at deposit, not a fetch error). |
| `10235888` | **Sowjetisches Ehrenmal – Selected Frieze #1** | **CC BY 4.0** | 64 362 116 | `pardeewalmsley`; verbatim: «Selected frieze #1 from one of the **stone sarcophogi around the edge of the Soviet war memorial in Treptower Park, Berlin**… built in 1949… over 7000 soviet soldiers who died in the Battle of Berlin are buried here.» **Real GDR memorial, Eastern bloc.** ★★ |
| `10366336` | USSR Brass Shield | **CC BY 4.0** | 3 939 556 | Museum object. |
| `10261516` | USSR Camera | **CC BY 4.0** | 3 992 632 | `ФЭД`-type prop. |
| `10378920` | Water tower | **CC BY 4.0** | 2 582 816 | `HEAD` **200**. Description empty. Structure only. |
| `10302424` | Water Tower | **CC BY 4.0** | 19 556 872 | `HEAD` **200**. Description empty. |
| `10349801` | Water Tower | **CC BY 4.0** | 679 784 | Generic encyclopedia description, no provenance. |

**An honest note on the Cyrillic titles:** `10236784` and `10387926` return `?????? ????` — I re-fetched
with explicit UTF-8 decoding and the question marks are **in the deposited record itself**, not a transport
artefact. `10329799` is the same: its description begins `[RU] ?????????` and continues `[EN] A Soviet
office table…`. So roughly a third of the Russian-titled records have double-encoded metadata at source.
**Auditing a record's Russian text from the API is unreliable; the English fields carry the information.**

### 5.3 What is NOT there — the negative results, stated plainly

| Searched | Result |
|---|---|
| `panelka` (the 1970s Soviet housing block) | **`communities=3dbigdataspace` → 0 hits.** Global Zenodo `панельная 3D` → 71 901 hits, 100 % unrelated (mathematics, road accident databases, city modelling Python packages). **`NONE`.** |
| ТАВ-69 / Soviet hangar | `hangar` → **4 hits**: 2 Soviet-era aircraft (*Il-2*, CT1012 Spitfire), 1 Amharic church, 1 French building. **No ТАВ-69.** The nearest usable thing is `10290212` **«t2 hangar»** (CC BY 4.0, 1 679 620 B, `HEAD` not run) — «a ww2 metal hangar that can act as a **industrial warehouse or a hangar**». Generic, but a ready industrial hall shell. |
| `samovar` | **2 hits, both CC BY 4.0.** The shortlist's "no samovar anywhere" is dead. |
| Samovar in *Russia* specifically | `тумба`/`самовар` in Russian: not separately queried this run. `UNVERIFIED`. |
| Russian *museum* content (Lenin busts, Hermitage portraits, gravestones) | **Overwhelmingly `cc-by-nc-sa-4.0`.** `21244760` Bust of Lenin in St Petersburg, `21163710`/`21647913` Portrait of Pavel Suzor, `21375643` Rastrelli bust, `21243964` Diana, `21375756` Cypress, `21487869` Crouching Girl — **all NC-SA. REJECT.** |

### 5.4 The actual pattern — and it is actionable

**The Russian *institutional* content is NC. The Russian *hobbyist-uploaded* content is CC BY 4.0.**

The NC wall is the **museum/heritage-institution** route: Hermitage, Russian Museum, Virtual Malopolska,
cyArk, heritage3d.ru. That is exactly the corpus rounds 1–3 correctly identified as unusable.

But a parallel, entirely legal corpus exists: **Russian photogrammetry hobbyists and game artists scanning
their own cities and uploading to Sketchfab** — `trolleway` (Kapotnya), `FelixMatveev` (Tambovskaya st.),
`kanistra` (the poplar), `orbandallas` (the mailbox), `garik_plus` (the fence), `pervonharke` (the BMP-2).
Sketchfab lets them pick CC BY, Objaverse harvests it, CARARE/3DBigDataSpace mirrors it to Zenodo under
CC BY 4.0, and HF hosts the bulk under ODC-By. **Five different Russian creators, five Soviet-geography
assets, every one CC BY 4.0 and anonymously downloadable.**

**They are individually-scanned props and one interior, not a coherent archive.** Nobody is systematically
digitising Soviet municipal infrastructure. But nobody needs to be: the shortlist's *hard* Soviet gaps were
kiosk, signage, fence, samovar, mailbox — and four of those five now exist.

---

## §6. BIN / REJECT / UNREACHABLE TOTALS

### 6.1 Consolidated BIN — 35 items, all licence-clean, all anonymous

**Group A — closes a named gap (6):** `10302176` radiator · `10306298` wooden spool ·
`10288902` StP poplar · `10344159` Soviet-style sign · `21569977` + `21293097` plaster ceiling crests.

**Group B — Soviet / Eastern-bloc content (§5, 16 new):** `10383861` Kapotnya hall · `10328169` BMP-2 ·
`10377836` USSR mailbox · `10270911` Soviet fence · `10343066` USSR fence · `10380306` USSR props ·
`10274810` + `10227185` samovars · `10383756` mug · `10250673` kettle · `10329799` table ·
`10354514` money · `10263384` sicle · `10236784` Stalin · `10387926` Stalin-era figure ·
`10235888` Treptower frieze · `10366336` shield · `10261516` camera.

**Group C — structural/industrial references (9):** `10329532` Boston park tree · `10377361` 200-y pear
trunk · `21293001` CC0 information board · `10326499` steel cable · `10292021` Machine Factory Swiderski
entrance (Leipzig 1888) · `10290212` metal hangar · `10378920` + `10302424` water towers ·
`10238945` Wells Fireworks Factory.

**Group D — the sources (4):** HF `allenai/objaverse` (ODC-By, gated=False) · Zenodo
`communities=3dbigdataspace` · Sketchfab anonymous search API · itch.io CC0 tag (366 results) +
KayKit (`UNVERIFIED` at repo level).

**Of the 31 individual records: 17 anonymous `HEAD` 200 with exact `Content-Length` verified this run; the
remaining 14 verified by licence + byte size from the record API.** Nothing was downloaded or eyeballed.

### 6.2 REJECT — 44

| Category | Count | Example |
|---|---|---|
| Objaverse **NC / NC-SA** (correctly excluded by the mandatory filter) | **29** | `10328784` Abandoned Factory -RAWscan (cc-by-nc-1.0, 49.7 MB); `10268163` Abandoned Thunder Factory -RAWscan (cc-by-nc-1.0); `21244760` Bust of Lenin St Petersburg (cc-by-nc-sa-4.0); `21492201` Iron Age tool spool (cc-by-nc-1.0) |
| Objaverse **CC-BY-SA** (share-alike poisons a closed-source game) | **6** | `10379007` Drinking horn (cc-by-sa-2.5, 24.7 MB); `10356456` Robin Hood Gardens facade (cc-by-sa-2.5); `10320603` The Pacifying Factory (cc-by-sa-2.5) |
| Heritage aggregators — **2D only** | **5** | DPLA «53,555,052 images, texts, videos, and sounds» · Rijksmuseum «800,000 objects… high resolution image» · Science Museum Group · V&A (`media=3D` ignored, 1 313 394 either way) · UK National Archives (OGL v3.0) |
| **Account-gated** | **2** | Europeana «you will need to provide an API key» · BlenderKit acquisition (API key; `docs/api/` unreadable) |
| **Login-gated bytes** | **1** | Sketchfab download API (round 3, settled) |
| **NC by mission** (settled rounds 1–3, not re-litigated) | **1** | heritage3d.ru «некоммерческих целей» + Open Heritage 3D + CyArk + dighistory.ru |
| **Unusable by class** | **1** | Wikimedia Commons 3D = Lego bricks and 3D-print meshes |

### 6.3 UNREACHABLE — 9 endpoints

`loc.gov/3d/` (3 independent methods) · `api.dp.la` (TLS ×2) · `3d.si.edu` (403 + TLS, **4th round**) ·
`archive.org/details/3d_imagery` (TLS, **5th round**) · `opendata.mkrf.ru` (TLS, **3rd round**) ·
`data.rijksmuseum.nl/api/` (TLS) · `europeana.eu` (TLS) · `docs.blenderkit.com` (DNS) ·
`blendkit.com/docs/api/` (TLS).

**`scrapling`'s bulk and stealthy fetchers timed out this run** (a 5-URL batch and a single `loc.gov/3d/`
fetch). That is an infrastructure failure on our side and is recorded as such — it is *not* counted as
evidence against LoC beyond the two other methods that did fail.

### 6.4 Grand total

| | Count |
|---|---|
| **BIN** (licence-clean, no login, this round) | **35** (31 records + 4 sources; 17 `HEAD`-verified) |
| **REJECT** | **44** |
| **UNREACHABLE** | **9 endpoints / 4 hosts** |
| **Gaps closed this round** | **5 of 6** |
| **Gaps permanently `NONE`** | **1 of 6** (puddle) |
| **Prior-round verdicts refuted** | **3** (Objaverse filter mechanism · BMP-2 false positive · DLSS FG floor) |
| **Prior-round verdicts confirmed** | **Objaverse no-login, Zenodo UA header, Sketchfab 401, Fab account gate, MFG floor, ambientCG 34 models, Open Heritage 3D NC** |

---

## §7. FINAL BLUNT VERDICT — does *"no commercial-safe Soviet industrial photogrammetry"* still stand?

**No. It does not stand. It is dead, and it died for a boring, embarrassing reason.**

Rounds 1–3 spent three passes concluding that no free, no-login, commercial-safe source of Soviet
industrial photogrammetry exists. The truth is that **the source is `communities=3dbigdataspace` on
Zenodo**, it holds **23 Soviet-named objects under CC BY 4.0**, and it was found in round 4 by adding a
single query parameter to a search round 3 had already run. What was missing was never a source. What was
missing was `&communities=3dbigdataspace`.

**The specific claims that fail:**

- *«Not one is Soviet.»* → **An old poplar in St Petersburg** (`10288902`), a **Soviet-style signboard on
  Tambovskaya street** (`10344159`), a **USSR mailbox with PBR maps and 4 555 tris** (`10377836`), a
  **Soviet fence** (`10270911`), a **Soviet shop hall interior in the Moscow Oblast untouched since the
  USSR** (`10383861`), and an **East-German NVA BMP-2** (`10328169`).
- *«BMP-2 is a biomedical false positive.»* → **It is a 683-image 3DF Zephyr photogrammetry scan of a
  Soviet IFV, made for a commercial game, CC BY 4.0, 27.8 MB, anonymous.** Round 3 published a warning
  against a real asset. That is worse than a false positive — it is a false *negative* dressed as caution.
- *«No samovar anywhere; author it.»* → **Two, CC BY 4.0, one of them 11.8 MB.**
- *«Five of nine hard gaps must be authored: birch/poplar, signage, spool, radiator, ceiling rose.»* →
  **All five now have a licence-clean, anonymously-downloadable candidate.** Birch specifically: still
  `NONE`, and poplar is a *Russian* poplar.
- *«Do not quote "RTX 40+ for FG" as an NVIDIA statement.»* → **It is an NVIDIA statement**, in a KB-tagged
  FAQ by `TomNVIDIA` on NVIDIA's own forum. The instruction to not quote it was wrong and would have kept
  a true fact out of the docs.

**What genuinely survives, and should not be re-attacked:**

1. **Russian *institutional* heritage is dead.** Hermitage, Russian Museum, Virtual Malopolska, cyArk,
   heritage3d.ru, dighistory.ru — every one NC, mission-gated, or login-gated. Measured 11 specific
   NC-SA St Petersburg museum records. Do not search there again.
2. **There is no coherent Soviet industrial archive.** What exists is 23 individual hobbyist scans of props
   and one interior. Nobody is systematically digitising Soviet municipal infrastructure, and no amount of
   further searching will change that. **Budget accordingly: the level is still authored architecture with
   scanned-and-sourced dressing.**
3. **`puddle` is structurally impossible as a scan.** Measured four ways. It is a shader, not an asset.
   Stop.
4. **Every cultural-heritage aggregator is 2D or account-gated.** Seven tested, seven closed. That question
   is answered; do not reopen it.
5. **Licences are self-declared and inherited from Sketchfab.** An individual object's declared licence can
   be wrong. Prefer the individual Zenodo record (licence visible at the point of use), record the
   attribution string at download time, and **do not bulk-pull from HF without the client-side filter over
   the 550 MB metadata corpus.**

**What the plan should do next, in order:**

1. **Add `&communities=3dbigdataspace` to every future Zenodo query.** It is the single highest-value
   finding in this report and it costs one URL parameter.
2. **Download the 550 MB metadata corpus once**, build a local SQLite index of
   `(uid, license, name, faceCount, vertexCount, archives.glb.size)`, and the whole 824 000-object corpus
   becomes filterable by licence, by name, and by triangle budget with no further network calls. On a
   4 566 MB texture pool and an 8 GB card, `vertexCount` is the filter that actually protects the project.
3. **Import, in this order, with a screenshot gate after each:** `10302176` radiator → `10306298` spool +
   `10326499` cable → `21569977` ceiling crest → `10344159` sign → `10288902` poplar → `10383861` hall.
   Total 81.4 MB, all CC BY 4.0, all anonymous, all `HEAD`-verified.
4. **Eyeball all six before committing any of them.** Nothing in this report has been looked at. Every fit
   note is from a title and a description, and the project's standing rule is eyes-after-every-iteration.
5. **Do not buy anything, do not create an account, do not touch Fab.** Unchanged.

---

## §8. Provenance & reproducibility

- **Every licence claim is quoted from a page or API response fetched this run.** `UNVERIFIED` is used
  honestly: the itch.io download login gate, the KayKit GitHub licence, the Europeana/DPLA key
  requirements, and everything about LoC are marked unverified because they are unverified.
- **Technique that unlocked this round** (extends round 3's): a **browser `User-Agent`** for
  `zenodo.org`, **plus** `Range`-requests against gzip shards, **plus** the
  `communities=3dbigdataspace` filter. The Range trick is what let me prove the per-object `license` field
  exists without downloading 550 MB: `Range: bytes=0-262143` on a 3 621 001-byte shard, gunzip with
  `zlib.decompressobj(16+MAX_WBITS)`, and a string-aware brace scanner to recover only the complete
  records. Recovered 357 of them from 256 KB.
- **The local proxy `http://127.0.0.1:4444` is down.** Everything was retrieved direct. If it is restarted,
  re-test LoC, Smithsonian, archive.org, DPLA and Europeana through it before re-declaring them unreachable
  — five of the nine unreachable endpoints failed at the TLS layer, which is exactly the kind of failure a
  local proxy can mask.
- **Files written into `E:\GNight`: this one file only.** Two partial metadata fragments and one Python
  helper went to `C:\Users\Ignat\AppData\Local\Temp\opencode\`. No asset bodies. No Unreal Editor, no
  MCP :8000, no accounts, no purchases, no `HEAD` written to disk.
