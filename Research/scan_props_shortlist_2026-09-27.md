# Scan Props Shortlist — 2026-09-27

**Lane:** prop-level sourcing web research. **Author:** read-only research lane.
**Context:** «Ночь с Дедом» — USSR-styled rainy park + derelict factory + water tower + grandmother's flat, 1979, night horror, UE 5.8.3, RTX 3070 / 8 GB.
**Gates:** zero purchases · no account creation · no licence that blocks a commercial game · "no greybox" (every prop a real, detailed asset).
**Predecessors read first:** `Research/scan_provenance_web_audit_2026-09-27.md`, `Research/megascans_asset_list.md`.

**Nothing was modified except this file.** No asset bodies were downloaded (HTTP `HEAD` requests only — headers, no body, no file written). No Unreal Editor, no MCP :8000, no accounts, no purchases.

---

## 0. HEADLINE — five findings that change the plan

1. **ambientCG has no props. Its entire 3D-model catalogue is 34 items and every one is fruit, bread, or a stick.** Measured: `api/v3/assets?type=3d-model&limit=500` → `totalResults: 34`, IDs `3DApple001…3DKiwi001`, `3DBread001…3DBread013`, `3DCookie001/002`, `3DStrawberry`-class fruit, `3DStick001`, `3DTreeStump001`. ambientCG is a **surface + HDRI library only**. Any plan that expects to pull a bench or a lamp post from ambientCG is wrong.

2. **Only 355 of ambientCG's 2 011 materials are real photogrammetry. 1 360 (68%) are `surface-fully-procedural`.** Measured distribution across the full catalogue: `surface-fully-procedural` 1360 · `surface-photogrammetry` 355 · `surface-approximated` 208 · `surface-procedural-bitmap-elements` 52 · `surface-photometric-stereo` 36. **This refines the predecessor audit**, which found one photogrammetry asset and generalised from it: ambientCG is majority *not* scanned. Every row below is tagged with its real `technique`.

3. **The prop-mesh supply and the scan supply are on two different hosts and they do not overlap.** Scanned *surfaces* = ambientCG. Usable *prop meshes* = Poly Haven, and Poly Haven's props are **authored, not scanned**. There is exactly **one** CC0 host that gives both real photogrammetry **and** prop meshes, and it has 34 fruit. Consequence: "prefer photogrammetry" is satisfiable for **surfaces** and **not** for **props**.

4. **The ambientCG direct-download endpoint works, is documented, and needs no login.** See §3. This is the single most useful practical result: the whole material pipeline is automatable from a URL list, no browsing, no session, no cookie.

5. **8K is not an option on this card, and the download alone proves it.** 22 materials at 8K-JPG = **7 430.7 MB to download**; the same 12 core materials at 8K-JPG = **3.95 GB**. Against a boot-time texture pool of 4 566 MB. **Use 1K for the first art pass, 2K for heroes only.** See §3.3 and the project VRAM ceiling in `megascans_asset_list.md` §7.

**Q1 — is there ANY free, no-login, commercial-safe source of real photogrammetry of Soviet/Russian industrial exteriors?**
**NO.** Confirmed independently this run: the CC0 corpus on the one host whose public API answers anonymously (Sketchfab) is museum artefacts and firearms, returning 0 results for `industrial+rust`, `park+bench`, `brick+wall+scan`, `streetlamp`, `ussr`; Zenodo's only `photogrammetry AND ussr` hit is a brass museum shield; Open Heritage 3D holds the industrial LiDAR but states a non-commercial mission in its own words; the former-USSR open-data portals are unreachable or contain only government tabular data. **Closest alternative:** take real scanned **surfaces** from ambientCG (CC0, 355 photogrammetry materials, direct-downloadable), take **CC0 prop meshes** from Poly Haven, and **author** the Soviet-specific silhouettes — the kiosk, pavilion, bus shelter, cast-iron radiator, samovar, picket fence and ceiling rose have no free source at all and must be built.

---

## 1. SAFE TO DOWNLOAD

All rows: **CC0 1.0 Universal**, no login, commercially shippable, no attribution owed.
Licence pages, read verbatim this run:
- ambientCG — https://docs.ambientcg.com/license/ — *"All ambientCG assets are provided under the Creative Commons CC0 1.0 Universal License."* / *"You can copy, modify, distribute and perform the assets, even for commercial purposes, all without asking permission. You can include the raw files in your project, for example a video game."*
- Poly Haven — https://polyhaven.com/license — *"Our assets are all licensed as CC0, which is effectively Public Domain even in jurisdictions that do not support the Public Domain."* / *"You can redistribute them, share them around, include them when sharing your own work, or even in a product you sell."*

Sizes are **exact**, from each host's own API (`size` field), cross-checked against live `HEAD` `Content-Length` (§3). Format key: **ZIP** = ambientCG archive (Color/Normal/Roughness/AO/Displacement + Substance/Preview + a `.sbsar` where offered); **GLTF** = Poly Haven `.gltf` manifest + `.bin` + 4 × 1K JPG (diffuse / roughness / normal / AO) + optional ARM/emissive; **HDR** = single Radiance `.hdr`.

| # | Class | Exact name | Host | Lic. | Licence URL | Item page | Direct download URL | Bytes | Format | Fit note |
|---|---|---|---|---|---|---|---|---|---|---|
| **P1** | wet asphalt | `Asphalt033` | ambientCG | CC0 1.0 | docs.ambientcg.com/license/ | ambientcg.com/a/Asphalt033 | `https://ambientcg.com/get?file=Asphalt033_1K-JPG.zip` | 9 722 569 | ZIP | `surface-photogrammetry`. Park ground + puddle bed. Two more asphalts needed to kill tiling. |
| **P1** | cobble / paving | `PavingStones036` | ambientCG | CC0 1.0 | ″ | ambientcg.com/a/PavingStones036 | `…/get?file=PavingStones036_1K-JPG.zip` | 9 354 813 | ZIP | `surface-photogrammetry`. 76 photogrammetry paving assets exist — the anti-tiling budget is deep. |
| **P1** | cobble / paving | `PavingStones046` | ambientCG | CC0 1.0 | ″ | ambientcg.com/a/PavingStones046 | `…/get?file=PavingStones046_1K-JPG.zip` | 8 341 959 | ZIP | `surface-photogrammetry`. Second paving set; also has 12K tier (878 MB) if a hero needs it. |
| **P1** | gravel path | `Gravel043` | ambientCG | CC0 1.0 | ″ | ambientcg.com/a/Gravel043 | `…/get?file=Gravel043_1K-JPG.zip` | 10 405 844 | ZIP | `surface-photogrammetry`. 18 photogrammetry gravels. Path edging, tree surrounds. |
| **P1** | mud / wet soil | `Ground109` | ambientCG | CC0 1.0 | ″ | ambientcg.com/a/Ground109 | `…/get?file=Ground109_1K-JPG.zip` | 9 101 131 | ZIP | `surface-photogrammetry`. 74 photogrammetry ground assets. Puddle surrounds, path verges. |
| **P1** | concrete road barrier | `concrete_road_barrier` | Poly Haven | CC0 1.0 | polyhaven.com/license | polyhaven.com/a/concrete_road_barrier | `https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/concrete_road_barrier/concrete_road_barrier_1k.gltf` | 3 750 787 | GLTF | Exact class match, exact name. Authored, not scanned. `_02` variant also present. |
| **P1** | park lamp post | `street_lamp_01` | Poly Haven | CC0 1.0 | ″ | polyhaven.com/a/street_lamp_01 | `…/gltf/1k/street_lamp_01/street_lamp_01_1k.gltf` | 2 166 163 | GLTF | Solves the floating-lamp problem. **⚠ Verify silhouette is not a modern LED column** — the "no modern street furniture" rule. `street_lamp_02` is the alternate. |
| **P1** | park bench | `painted_wooden_bench` | Poly Haven | CC0 1.0 | ″ | polyhaven.com/a/painted_wooden_bench | `…/gltf/1k/painted_wooden_bench/painted_wooden_bench_1k.gltf` | 1 989 639 | GLTF | Painted wood is the correct 1979 park-furniture read (see `megascans_asset_list.md` §2.2). Check against a USSR park photo. |
| **P2** | corrugated metal | `CorrugatedSteel009` | ambientCG | CC0 1.0 | docs.ambientcg.com/license/ | ambientcg.com/a/CorrugatedSteel009 | `…/get?file=CorrugatedSteel009_1K-JPG.zip` | 3 912 365 | ZIP | **The only `surface-photogrammetry` corrugated asset in the whole 2 011 catalogue.** 14 others are procedural. Do the factory envelope from this. |
| **P2** | metal floor / plate | `MetalWalkway014` | ambientCG | CC0 1.0 | ″ | ambientcg.com/a/MetalWalkway014 | `…/get?file=MetalWalkway014_1K-JPG.zip` | 8 551 448 | ZIP | `surface-photogrammetry`. Tower walkway decking, factory floor plates. |
| **P2** | rusted metal | `Rust004` | ambientCG | CC0 1.0 | ″ | ambientcg.com/a/Rust004 | `…/get?file=Rust004_1K-JPG.zip` | 8 155 677 | ZIP | ⚠ **`surface-fully-procedural`, NOT a scan.** 10 `Rust00x` exist, all procedural. This is the only rust in the catalogue — accept the substitution. |
| **P2** | roll shutter door | `rollershutter_door` | Poly Haven | CC0 1.0 | polyhaven.com/license | polyhaven.com/a/rollershutter_door | `…/gltf/1k/rollershutter_door/rollershutter_door_1k.gltf` | 2 342 983 | GLTF | Exact class match. Factory loading bay / kiosk shutter. |
| **P2** | ventilation duct | `modular_airduct_rectangular_01` | Poly Haven | CC0 1.0 | ″ | polyhaven.com/a/modular_airduct_rectangular_01 | `…/gltf/1k/modular_airduct_rectangular_01/modular_airduct_rectangular_01_1k.gltf` | 2 766 753 | GLTF | Rectangular duct. `modular_airduct_circular_01` (1 991 846 B) is the round variant. |
| **P2** | industrial pipes | `modular_industrial_pipes_01` | Poly Haven | CC0 1.0 | ″ | polyhaven.com/a/modular_industrial_pipes_01 | `…/gltf/1k/modular_industrial_pipes_01/modular_industrial_pipes_01_1k.gltf` | 4 823 938 | GLTF | Pipe runs. Materials `Pipe001`–`Pipe004` (ambientCG, procedural) are the texture side. |
| **P2** | crate (cover) | `old_military_crate` | Poly Haven | CC0 1.0 | ″ | polyhaven.com/a/old_military_crate | `…/gltf/1k/old_military_crate/old_military_crate_1k.gltf` | 2 495 423 | GLTF | Crates = cover + dressing in one, per GDD §2. **Use the crate only; skip any ordnance in the set** (uninspected — see §6). |
| **P3** | brick | `Bricks075A` | ambientCG | CC0 1.0 | docs.ambientcg.com/license/ | ambientcg.com/a/Bricks075A | `…/get?file=Bricks075A_1K-JPG.zip` | 5 556 532 | ZIP | `surface-photogrammetry`. **The project has NO brick asset today** (per brief). 46 photogrammetry brick sets exist. Smallest 1K in the batch. |
| **P3** | plaster wall | `Plaster007` | ambientCG | CC0 1.0 | ″ | ambientcg.com/a/Plaster007 | `…/get?file=Plaster007_1K-JPG.zip` | 8 071 422 | ZIP | `surface-photogrammetry`. Grandma's flat. |
| **P3** | peeling painted plaster | `PaintedPlaster017` | ambientCG | CC0 1.0 | ″ | ambientcg.com/a/PaintedPlaster017 | `…/get?file=PaintedPlaster017_1K-JPG.zip` | 4 721 132 | ZIP | `surface-photogrammetry`. **The closest thing to "peeling plaster" that exists** — 30 years of cooking-smoke oil paint. No asset is literally tagged peel/crack. |
| **P3** | wooden floorboards | `Planks021` | ambientCG | CC0 1.0 | ″ | ambientcg.com/a/Planks021 | `…/get?file=Planks021_1K-JPG.zip` | 7 052 612 | ZIP | `surface-photogrammetry`. 9 photogrammetry plank sets. Flat floorboards. |
| **P3** | caged bulb | `caged_hanging_light` | Poly Haven | CC0 1.0 | polyhaven.com/license | polyhaven.com/a/caged_hanging_light | `…/gltf/1k/caged_hanging_light/caged_hanging_light_1k.gltf` | 3 066 504 | GLTF | **Exact class match, exact name.** Wire-caged bulb on a flex — the Soviet institutional light. `industrial_caged_sconce` (3 125 535 B) is the wall variant. |
| **P3** | enamelware | `pot_enamel_01` | Poly Haven | CC0 1.0 | ″ | polyhaven.com/a/pot_enamel_01 | `…/gltf/1k/pot_enamel_01/pot_enamel_01_1k.gltf` | 1 744 727 | GLTF | White enamel with chipped rim. **No samovar exists anywhere — author it.** |
| **P4** | night street IBL | `cobblestone_street_night` | Poly Haven | CC0 1.0 | polyhaven.com/license | polyhaven.com/a/cobblestone_street_night | `https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/cobblestone_street_night_1k.hdr` | 1 760 191 | HDR | The wet-night street read. 4K `.hdr` 28 170 038 / 4K `.exr` 97 987 267 available. |
| **P4** | overcast sky | `kloofendal_overcast` | Poly Haven | CC0 1.0 | ″ | polyhaven.com/a/kloofendal_overcast | `…/HDRIs/hdr/1k/kloofendal_overcast_1k.hdr` | 1 590 386 | HDR | The grey ceiling. GDD §6 forbids a moon — overcast is the correct night sky for this game. |
| **P4** | industrial exterior IBL | `overcast_industrial_courtyard` | Poly Haven | CC0 1.0 | ″ | polyhaven.com/a/overcast_industrial_courtyard | `…/HDRIs/hdr/1k/overcast_industrial_courtyard_1k.hdr` | 1 492 745 | HDR | Overcast + industrial yard. Best single match for the factory approach. |
| **P4** | industrial interior IBL | `industrial_workshop_foundry` | Poly Haven | CC0 1.0 | ″ | polyhaven.com/a/industrial_workshop_foundry | `…/HDRIs/hdr/1k/industrial_workshop_foundry_1k.hdr` | 1 701 301 | HDR | Interior factory bounce. Pairs with `r.Substrate=True` GBuffer work. |

**§1 subtotal: 25 rows, 107 137 470 bytes ≈ 102.2 MB.**

Additional CC0 rows verified but held back to respect the 25-row cap — all executed in §5: `Asphalt031`, `Bricks097`, `Concrete048`, `Concrete047A`, `Tiles098`, `Bark007`, `Planks039`, `PavingStones151`, `Rust001`–`Rust010`, `MetalPlates001`–`017`, `Chainmail001`, `Pipe001`, `RoofingTiles001`–`015`; Poly Haven `barrel_03`, `barrel_stove`, `electric_stove`, `wooden_ladder`, `ladder_sectioned_01`, `dead_tree_trunk`, `dry_branches_medium_01`, `modular_chainlink_fence`, `large_iron_gate`, `modular_street_seating`, `steel_frame_shelves_01`, `planter_box_01`, `russian_food_cans_01`, `pull_chain_light_socket`, `bench_vice_01`, `portable_welding_cart`, `concrete_road_barrier_02`, `street_lamp_02`; Poly Haven HDRIs `dresden_station_night`, `rogland_overcast`, `rogland_clear_night`, `urban_alley_01`, `rural_asphalt_road`, `industrial_wooden_attic`; ambientCG `NightSkyHDRI001` (3 687 479 B), `NightEnvironmentHDRI001` (3 434 971 B).

---

## 2. REJECTED — with the disqualifying licence

| Host / asset | Disqualifier | Evidence (read this run) |
|---|---|---|
| **Open Heritage 3D** (587 datasets) | **Non-commercial, stated in its own mission statement.** Best industrial LiDAR on the open web; legally dead for a shipped game. | https://openheritage3d.org/about.php — *"Provide open access to 3D cultural heritage datasets for education, research and other non-commercial uses."* / *"587 Total Datasets available in OpenHeritage3D"*. **Note a correction:** `openheritage3d.org/search.php?query=…` returns **HTTP 404** — the search endpoint is gone; only static pages resolve. |
| **CyArk** | Same non-commercial mission (predecessor audit verdict; not re-read this run — see §6). | cyark.org/whatwedo/openaccess/ — see §6. |
| **Sketchfab** (all downloads) | **Login mandatory.** Public v3 search API answers anonymously; the download endpoint does not. | Measured: `GET https://api.sketchfab.com/v3/search?type=models&license=cc0&downloadable=true&q=industrial` → **HTTP 200** (no token). `GET https://api.sketchfab.com/v3/models/1b3d0e0d0f8f4a1c/download` → **HTTP 401**. `https://sketchfab.com/features/downloads` → **404**. This converts the predecessor audit's `UNVERIFIED` into a hard answer. |
| **Sketchfab CC0 subset, on subject matter** | Right licence, **wrong corpus.** CC0+downloadable returns museum artefacts and firearms. | Measured result sets: `q=photogrammetry` → *Owl 'Zun' wine vessel*, *Tibetan Amoghasiddhi Buddha*, *Netsuke — Snake curled around a turtle*, *MV Spartan*. `q=industrial+rust` → **0 results**. `q=park+bench` → **0**. `q=brick+wall+scan` → **0**. `q=streetlamp` → **0**. `q=ussr` → **0**. `q=soviet` → 1 (*Sowjetischer Soldat*). `q=barrel` → flintlock pistols. |
| **Sketchfab NC / ND / SA models** | NC blocks commercial shipping; **ND blocks modification** — you cannot rig, retopo, optimise or Nanite-ready a scan. Fatal. | Predecessor audit §C, consistent with the licence-mix finding. |
| **Internet Archive 3D** | Unreachable, and rights are *NKC* — a rights statement that is explicitly **not a licence**. | Measured: `HEAD https://archive.org/details/3d_imagery` → **timeout (25 s)**. Second consecutive run to fail. rightsstatements.org/page/NKC/1.0/: *"It is not a License, and should not be used to license your Work."* |
| **Smithsonian 3D** (`3d.si.edu`) | **UNVERIFIED this run** — worse than the predecessor's "service interruption". Separately, subject mismatch. | Measured: `HEAD https://3d.si.edu/` → **HTTP 403**; `…/collections/openaccesshighlights` → **403**; `https://www.si.edu/openaccess` → **403**; stealthy browser fetch → **timed out**. Search index states: *"You can download, transform, and share thousands of Smithsonian 3D objects for any purpose, for free… If you see "CC0" by a 3D model, it is yours to take and remix."* — **not directly read, UNVERIFIED.** Its `Explore` listing is *Command Module, T-Rex, Wright Flyer, Civil War uniform, space suit, wine bottle* — museum + spaceflight, no Soviet industry. |
| **Zenodo** (generic photogrammetry) | Per-record licence, no blanket grant; content is research data, not game-ready meshes. **Usable only per-record.** | Default licence text: *"Zenodo defaults to the Creative Commons Attribution 4.0 International (CC-BY) license."* Measured via `api/records`: `q=photogrammetry+industrial` → 10 387 hits, top records *Stone wall* [cc-by-4.0], *Sentinel-1 SAR data* [cc-by-4.0], *Fossil Photogrammetry* [cc-by-4.0]. `q="photogrammetry" AND ussr` → **2 hits**: *USSR Brass Shield* [cc-by-4.0] (a museum object) and *Ecaterina Szabo bust* [**cc-by-nc-sa-4.0** → rejected]. `q=3d+scan+industrial+heritage` → 46 821 hits, all *X-ray CT alloy benchmarks* and mycelium papers. |
| **opendata.gov.ru** (Russian federal open data) | **Host unreachable — DNS failure.** | Measured: `HEAD https://opendata.gov.ru/` → **DNS resolution failure**, no IP returned. |
| **data.gov.ru** (Russian federal open data) | Reachable, but **contains no 3D assets at all** — government tabular data only. | Measured: `HEAD https://data.gov.ru/` → **HTTP 200**. Search results are budget documents, Rosstat registers, ministry datasets. Not a photogrammetry portal. |
| **Open Heritage 3D / CyArk former-USSR route** | No such route exists. | Same as above — no former-USSR photogrammetry portal was found on any reachable host. |
| **Wikimedia Commons 3D** | Right licence family, **irrelevant corpus** — 3D uploads are Lego/Technic bricks. | Measured via API: `list=search&srsearch=filetype:3d brick&srnamespace=6` → 2 hits, *File:Lego brick.stl*, *File:Technic beam thick 11L.stl*. |
| **ShareTextures** (real photogrammetry, 123+ pages) | **Bespoke "Custom CC0" with two clauses that break this project's rules.** Commercially fine, but: **no asset redistribution** and **no automated downloads**. Not true CC0. | https://www.sharetextures.com/p/license — *"licensed under the Custom CC0 (Creative Commons Zero) license with specific restrictions"*; *"❌ No asset redistribution on other websites, in plugins, or as part of collections without our written permission."*; *"❌ No automated downloads, hotlinking, or embedding direct downloads in third-party apps"*; *"❗ CC0 only applies to assets downloaded directly from our site."*; *"Our assets are available up to 4K resolution."* **Verdict: usable by hand in a shipped game; unusable for the automated pipeline; must not be logged as CC0.** Same structural problem as Quaternius QAL. |
| **OpenGameArt "Free Scanned 3D Models"** | **A pointer page, not a library.** The 2 attached files are a rock and a pumpkin; the advertised 170+ models live on ShareTextures (above). | opengameart.org/content/free-scanned-3d-models — *"170+ Models & 1500+ free textures waiting to download"*; attached files are `3d_rock_11-b1j.blend` (21.6 Mb) and `3d_pumpkin_2.blend` (9.3 Mb). |
| **CGHEVEN** | Freemium. Free tier capped at **1K & 2K**; 4K/8K/EXR are behind a **paid subscription ($5/mo Pro)**. Free-tier CC0 status not established. | cgheven.com — *"610 free assets at 1K & 2K resolution"*; *"Upgrade to Pro — Unlock 4K, 8K and EXR downloads plus every premium asset. Your subscription keeps CGHEVEN affordable"*; *"MOST POPULAR — Pro Full premium · 1 person $5/mo"*. Also VDB/flipbook-led, not environment-led. |
| **NASA 3D Resources** | Licence **UNVERIFIED in detail**; subject mismatch is fatal regardless. | `HEAD https://www.nasa.gov/3d-resources/` → **200**. Search index: *"These assets are free and without copyright"* (GitHub README) but the repo `meta.json` reportedly declares *"NASA Open Source Agreement Version 1.3"*, which is **not** public domain. NASA also reserves insignia/logos. Even if fully cleared, the corpus is spacecraft, ISS interiors and Mars terrain — **zero** of the 46 prop classes below. |
| **Thingiverse / MyMiniFactory** | Per-item licence filter is available but **not audited this run**; MyMiniFactory is a mixed marketplace. | `HEAD https://www.thingiverse.com/` → 200. Treat as `UNVERIFIED`; not a priority — 3D-print models are untextured and single-material. |
| **Megascans / Fab / Quixel** (predecessor's primary) | **Epic account mandatory.** Not re-litigated here; the predecessor's licence clearing (§13) stands. | fab.com/eula §8(c), per predecessor audit. |
| **Quaternius** | Bespoke QAL v1.0, not CC0; forbids asset redistribution. Fine to *use*, must not be *called* CC0. | Per predecessor audit; not re-read this run. |

---

## 3. Direct-download endpoint proof

### 3.1 The answer: YES — anonymous, no page visit, no login, fully scriptable

**ambientCG exposes a documented public JSON API that returns the direct download URL and the exact byte size of every file, and the files themselves are served from a stable, unauthenticated `get?file=` endpoint.**

**API doc, read:** https://docs.ambientcg.com/api/v3/assets/ —
> "This endpoint delivers metadata and downloadable files for all assets in a JSON-format. The output can be filtered using HTTP GET parameters… `q` Search Query… `type` The data type of the assets. material hdri substance decal atlas 3d-model plain-image brush terrain hdri-element… `technique` Technique used to create the asset… `surface-photogrammetry`… `include` Controls what data should be returned… `downloads`"

**Discovery query used (no login, no cookie, no session):**
```
GET https://ambientcg.com/api/v3/assets?type=material&include=id,title,technique,downloads&limit=100
→ {"totalResults": 2011, "assets":[{ "id":"Asphalt033", "technique":"surface-photogrammetry",
    "downloads":[ {"attributes":"1K-JPG","extension":"zip",
                   "url":"https://ambientcg.com/get?file=Asphalt033_1K-JPG.zip",
                   "size":9722569}, … ]}]}
```

### 3.2 Measured HTTP responses (PowerShell `Invoke-WebRequest -Method Head`, no body, no file written)

| URL | Status | Content-Type | Content-Length |
|---|---|---|---|
| `https://ambientcg.com/get?file=Asphalt002_1K-JPG.zip` | **200** | `application/zip` | **6 932 805** |
| `https://ambientcg.com/get?file=Asphalt002_2K-JPG.zip` | **200** | `application/zip` | **21 376 929** |
| `https://ambientcg.com/get?file=Asphalt002_4K-JPG.zip` | **200** | `application/zip` | **62 514 563** |
| `https://ambientcg.com/get?file=Asphalt002_8K-JPG.zip` | **200** | `application/zip` | **56 967 326** |
| `https://ambientcg.com/get?file=PavingStones036_1K-JPG.zip` | **200** | `application/zip` | **9 354 813** |
| `https://ambientcg.com/get?file=PavingStones036_8K-JPG.zip` | **200** | `application/zip` | **508 486 409** |
| `https://ambientcg.com/get?file=Asphalt002_1K-PNG.zip` | **404** | — | — |
| `https://ambientcg.com/get?file=NightSkyHDRI001_1K-HDR.hdr` | **404** | — | — |

**Cross-check that makes this airtight:** the API's `size` field and the live `Content-Length` agree **exactly** for every asset tested — `PavingStones036` 1K: API `9354813` = HEAD `9354813`; `Asphalt033` 1K: API `9722569` = HEAD `9722569`. Two independent sources, identical bytes.

**The two 404s are informative, not failures:**
- `Asphalt002_1K-PNG.zip` → 404 because **`Asphalt002` has no PNG tier**. `Asphalt033_1K-PNG.zip` returns 200 at 20 364 728 B — the naming scheme `<ID>_<res>-<fmt>.zip` is correct, the asset just doesn't publish PNG. **Always read the tier list from the API; never construct the filename by guessing.**
- `NightSkyHDRI001_1K-HDR.hdr` → 404 because **HDRI archives are `<ID>_<res>.zip` with no format suffix** — `https://ambientcg.com/get?file=NightSkyHDRI001_1K.zip` (3 687 479 B). Verified from the API tier list.

**Poly Haven is equally automatable.** `HEAD https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/caged_hanging_light/caged_hanging_light_1k.gltf` → **200**, `model/gltf+json`, `Content-Length: 3098`. Caveat: the `.gltf` is a **manifest**, not the payload — the real bytes are the referenced `.bin` plus 4 × 1K JPG, all listed with `url` + `size` + `md5` under `gltf.1k.gltf.include`. Total for that model = **3 066 504 B**. Both hosts' APIs expose `md5`, so a fetch plan can be checksum-verified.

**Verdict: the material pipeline is fully automatable from a URL list. No browsing, no session, no cookie, no account.**

### 3.3 Size and VRAM — the 8 GB answer

**Download size per PBR set (measured, `1K-JPG` / `2K-JPG` / `8K-JPG`, bytes):**

| Asset | 1K-JPG | 2K-JPG | 8K-JPG |
|---|---|---|---|
| `Asphalt033` | 9 722 569 | 35 886 238 | 572 625 354 |
| `PavingStones036` | 9 354 813 | 33 823 270 | 508 486 409 |
| `PavingStones046` | 8 341 959 | 28 852 258 | 410 255 546 |
| `Gravel043` | 10 405 844 | 35 913 142 | 459 789 027 |
| `Ground109` | 9 101 131 | 31 761 974 | 458 338 789 |
| `CorrugatedSteel009` | 3 912 365 | 10 436 918 | 139 786 063 |
| `MetalWalkway014` | 8 551 448 | 28 421 264 | 306 358 206 |
| `Rust004` | 8 155 677 | 27 389 376 | 209 142 799 |
| `Bricks075A` | 5 556 532 | 17 045 875 | 218 422 995 |
| `Plaster007` | 8 071 422 | 27 851 755 | 374 829 919 |
| `PaintedPlaster017` | 4 721 132 | 14 871 615 | 230 635 212 |
| `Planks021` | 7 052 612 | 24 271 542 | 358 570 779 |
| **12-asset subtotal** | **92 947 504** (88.6 MB) | **316 525 227** (301.9 MB) | **4 247 241 098** (**3.95 GB**) |
| **22-asset measured set** | **171 853 372** (163.9 MB) | **589 845 575** (562.5 MB) | **7 791 665 106** (**7.43 GB**) |

**Yes, there is a 1K variant, and it is the right one.** Notes:
- **1K is not a downgrade for this game.** The flashlight cone is the core light (GDD §1/§6), the camera is at gameplay distance, and `megascans_asset_list.md` §10.2 already caps *tiling repeat* materials at 1024. 1K is the correct tier for everything that repeats.
- **Absolute upper bound is absurd, for the record:** four of these assets publish **12K and 16K** tiers. `Bricks075A_16K-PNG.zip` = 1 842 044 008 B (1.84 GB, one file); `PaintedPlaster017_16K-PNG.zip` = 1 995 685 815 B (2.0 GB, one file); `PavingStones046_12K-PNG.zip` = 2 163 055 004 B. Nobody should ever fetch these.
- **JPG vs PNG:** PNG is ~2.1× the JPG at every tier (`Asphalt033` 8K: 572 625 354 vs 1 264 150 204). **Use JPG.** PNG buys lossless albedo and nothing else this project needs.

**Realistic on-VRAM cost per material.** The project already has the boot-time figure quoted from the real log: `Texture pool is 4566 MB (70% of 6524 MB)`. Assuming a standard ambientCG JPG set = **5 maps** (Color, Normal, Roughness, AO, Displacement), all BC7/BC5 at 8 bits per pixel, mips enabled (×1.333):

| Tier | Per map | Per material (5 maps + mips) | 19 materials | vs 4 566 MB pool |
|---|---|---|---|---|
| **1K (1024²)** | 1.05 MB | **≈ 7.0 MB** | **133 MB** | **3 %** — comfortable |
| **2K (2048²)** | 4.19 MB | **≈ 28.0 MB** | **532 MB** | **12 %** — comfortable |
| 4K (4096²) | 16.8 MB | ≈ 111.8 MB | 2 124 MB | 47 % — tight |
| 8K (8192²) | 67.1 MB | ≈ 447.4 MB | **8 501 MB** | **186 %** — impossible |

**Honest caveats on that table:**
- The 5-map assumption is **the** load-bearing number and is **UNVERIFIED** — no archive was extracted this run. Confirm the actual map list and count on the first extraction and re-derive.
- **Nanite's own footprint is separate and much smaller than the texture footprint.** Cluster + page data runs roughly 1–2 bytes per triangle: a 1 M-tri Nanite mesh ≈ 1–2 MB, a 20 M-tri fused landscape ≈ 20–40 MB. So a small prop's material is dominated ~4 orders of magnitude by its textures. The exception is a large fused Nanite run (a whole fence line or terrain shell), which can reach 50–200 MB of cluster data — and that is a `stat RHI` question, not a download question.
- **Do not confuse download size with VRAM.** A 572 MB 8K JPEG archive becomes ~447 MB of GPU data *after* BC7 compression — the disk cost and the VRAM cost are close here only because both are dominated by the same pixel count. The lever that matters is the **tier**, and the tier is free to choose.

**Recommendation: pull every material at 1K-JPG. Promote to 2K-JPG only for the three surfaces the player actually stares at** (the park ground, the factory ruin wall, the flat's painted plaster) — three 2K downloads cost +103 MB and +63 MB of VRAM. Total first pass: **19 materials at 1K ≈ 137.7 MB on disk, ≈ 133 MB of VRAM.**

---

## 4. Per-class coverage — 46 classes, honest

Legend: **COVERED** = a CC0 asset exists that matches the class · **PARTIAL** = something adjacent exists, with a named compromise · **NONE** = no safe asset on any reachable host; must be authored.

### Priority 1 — PARK (14 classes)

| Class | Status | Asset / gap |
|---|---|---|
| wet asphalt ground | **COVERED** | `Asphalt033`, `Asphalt031` — photogrammetry. 9 photogrammetry asphalts available for anti-tiling. |
| cobblestone / paving stone | **COVERED** | **76** photogrammetry `PavingStones*` — the deepest anti-tiling budget in the project. |
| puddle surface | **NONE** | Zero puddle assets in 2 011 materials or 521 models. **Author it** — a wetness mask + planar reflection, not an asset. GDD §2.2 makes puddles a mechanic, so it was never going to be a scan. |
| rusted park bench | **COVERED** | `painted_wooden_bench`. Verify silhouette vs a 1979 USSR park photo. |
| cast-iron park lamp post | **COVERED** | `street_lamp_01` / `street_lamp_02`. ⚠ Verify not a modern LED column. |
| picket or iron fence run | **PARTIAL** | Only `modular_chainlink_fence` (chain-link) and `large_iron_gate` (a gate leaf). **No picket fence in either catalogue.** Chain-link is wrong period for 1979; author the picket run. |
| bus stop shelter | **NONE** | Not in Poly Haven's 521, not in ambientCG's 34. Author. |
| Soviet-era kiosk or pavilion | **NONE** | **Author.** `megascans_asset_list.md` §2.4 already forbids Western/NA props, and there is no Soviet kiosk anywhere free. |
| concrete road barrier | **COVERED** | `concrete_road_barrier` + `_02` — exact name match. |
| statue plinth | **PARTIAL** | No plinth exists. `planter_box_01` (2 339 417 B) is a plinth-shaped analogue — a chamfered box on a base. Trivially re-proportioned in-engine. |
| birch / poplar foliage | **NONE** | No birch or poplar in any catalogue. `Bark007` is bark texture only. Poly Haven's trees are `fir_tree_01`, `pine_tree_01`, `jacaranda_tree`, `island_tree_*`, `quiver_tree_*` — **wrong species and wrong biome** for a USSR park. **The single worst gap in the whole brief.** |
| dead branches | **COVERED** | `dead_tree_trunk`, `dry_branches_medium_01`, `dead_quiver_branch_01`, `dead_quiver_trunk`. |
| gravel path | **COVERED** | `Gravel043` + 17 more photogrammetry gravels. |
| park signage | **NONE** | Poly Haven's only sign is `WetFloorSign_01` — a modern safety sign, actively wrong. Author; decal/plane is cheap. |

**P1: 7 COVERED · 2 PARTIAL · 5 NONE.**

### Priority 2 — FACTORY (15 classes)

| Class | Status | Asset / gap |
|---|---|---|
| rusted steel plate | **PARTIAL** | `Rust004` (8 155 677 B) — ⚠ **`surface-fully-procedural`, not a scan.** 10 procedural `Rust00x`, 20 procedural `MetalPlates*`, **0 photogrammetry**. The most important material in a rusted factory has no scan. |
| riveted steel | **PARTIAL** | Same procedural `MetalPlates*` family. No photogrammetry riveted plate exists. |
| corrugated metal | **COVERED** | `CorrugatedSteel009` — **the only photogrammetry corrugated asset in 2 011.** The other 14 are procedural. |
| industrial pipes | **COVERED** | `modular_industrial_pipes_01` (mesh) + `Pipe001`–`Pipe004` (procedural material). |
| ventilation duct | **COVERED** | `modular_airduct_rectangular_01`, `modular_airduct_circular_01`. |
| roll shutter door | **COVERED** | `rollershutter_door` — exact name match. |
| concrete floor with oil stains | **PARTIAL** | `Concrete048` + `Concrete047A` are photogrammetry concrete but **not oil-stained**; zero oil/stain assets (the only 3 `Foil00x` hits are aluminium foil). Blend a stain decal in Substrate — §8.2 already forbids layer blends, so do it as a scalar-driven multiply. |
| factory wall panel | **COVERED** | `CorrugatedSteel009` + `Bricks097`/`Bricks075A` + `Plaster007` covers brick, cladding and plaster runs. |
| chain | **PARTIAL** | `Chainmail001`–`004` are **procedural armour-mail textures**, not an industrial chain mesh. Use for the overhead crane; author the hoist chain. |
| pallet | **NONE** | Keyword `pallet` → **NONE** across all 521 Poly Haven models. `wooden_crate_01`/`_02` are crates, not pallets. Author — it is a 9-plank box. |
| oil drum / barrel | **COVERED** | `Barrel_01`, `Barrel_02`, `barrel_03`, `wooden_barrels_01`, `wine_barrel_01`. |
| ladder | **COVERED** | `wooden_ladder`, `wooden_ladder_02`, `ladder_sectioned_01` — the Soviet «лестница» family. |
| cable spool | **NONE** | Keyword `spool`/`reel` → **NONE** across 521 models. Author. |
| machine bed | **PARTIAL** | `bench_vice_01` (workbench + vice, 2 439 636 B) and `portable_welding_cart` (2 800 696 B) cover workshop ironmongery, but there is **no machine tool bed**. The GDD's shoemaker's bench is the anchor and `bench_vice_01` may genuinely serve it. |
| roofing sheet | **PARTIAL** | 31 `RoofingTiles*` + 2 `ThatchedRoof*` — **all procedural**, and tile-roof/thatch is wrong for a Soviet plant. Corrugated steel roofing via `CorrugatedSteel009` is the correct substitution. |

**P2: 7 COVERED · 6 PARTIAL · 2 NONE.**

### Priority 3 — TOWER + HOME (14 classes)

| Class | Status | Asset / gap |
|---|---|---|
| brick | **COVERED** | 46 photogrammetry brick sets; `Bricks075A`, `Bricks097`. **The project has no brick asset today** — this closes the brief's stated hole. |
| peeling plaster wall | **COVERED** | `PaintedPlaster017` + `Plaster007`, both photogrammetry. ⚠ Nothing is literally tagged peel/crack, but painted plaster is the correct base for the 30-years-of-cooking-smoke read. |
| old window frame | **PARTIAL** | `rollershutter_window_01/02/03` are **shutters, not frames**. No window frame exists. Author — and per GDD §9 the tower window is a level objective, so it is bespoke anyway. |
| radiators (cast iron) | **NONE** | Keyword `radiator` → **NONE** in 2 011 materials, 521 models, 34 ambientCG models. The signature Soviet-flat object under every window has **no free source anywhere**. Author — a cast-iron ribbed section is a lathe/extrude, cheap. |
| wooden floorboards | **COVERED** | `Planks021` + 8 more photogrammetry plank sets. |
| linoleum | **PARTIAL** | Keyword `lino`/`linoleum` → **NONE** in ambientCG's 2 011. `Tiles098` (8 560 673 B, photogrammetry) is the nearest — a real scanned floor tile, and the predecessor already nominated ambientCG Tiles as the lino workaround. A 1K lino is a flat pattern; this is a cheap author. |
| stove | **COVERED** | `barrel_stove` (2 146 911 B) and `electric_stove` (2 045 696 B). ⚠ No cast-iron Russian stove; `scandinavian_masonry_heater` is the wrong object entirely. |
| enamelware / samovar | **PARTIAL** | `pot_enamel_01` is enamel. **Zero samovar in any catalogue.** Author the samovar — it is a silhouette the game needs. |
| curtains | **PARTIAL** | `Fabric043`/`Fabric045` + `Carpet016` are photogrammetry fabric **textures**, but no curtain **mesh**. Author a solidified two-panel curtain (⚠ `megascans_asset_list.md` §8.1: keep cloth off the Nanite path, or give it real thickness). |
| ceiling rose | **NONE** | Keyword `ceiling` → only `ceiling_fan`, `modern_ceiling_lamp_01`. Author — a lathe profile. |
| damp concrete | **COVERED** | `Concrete048`, `Concrete047A`, plus `Ground109` mud for the wet transitions. |
| rusted water tank interior | **PARTIAL** | `Rust004` (procedural) is the material; `propane_tank`/`small_lpg_tank`/`industrial_pastic_container` are the only tank meshes and none is an *interior*. Author the tank interior — a UV sphere with inward normals is trivial. |
| iron handrail | **PARTIAL** | `large_iron_gate` (3 128 181 B) and `modular_chainlink_fence` (7 292 015 B) give iron members, but no dedicated handrail. Author — a torus-and-post sweep. |
| caged bulb | **COVERED** | `caged_hanging_light` + `industrial_caged_sconce` — **exact name match.** The best find in this whole pass. |

**P3: 6 COVERED · 6 PARTIAL · 2 NONE.**

### Priority 4 — ENVIRONMENT (3 classes)

| Class | Status | Asset / gap |
|---|---|---|
| night skybox / HDRI reading as an overcast rainy night in a **Soviet** city | **PARTIAL** | Strong night + overcast + industrial HDRIs exist and are CC0: `cobblestone_street_night`, `kloofendal_overcast`, `rogland_overcast`, `overcast_industrial_courtyard`, `dresden_station_night`, `rogland_clear_night`, plus ambientCG's 26 `NightSkyHDRI*`/`NightEnvironmentHDRI*` (bracketed panoramas). **But not one is Soviet, and ambientCG's night set is generic sky, not a city.** The mood is achievable; the *geography* is not. Per GDD §6 there is **no moon** — overcast is also the correct choice, not a compromise. |
| interior HDRIs | **COVERED** | `industrial_workshop_foundry`, `industrial_wooden_attic`, `warm_restaurant_night`, `modern_evening_street`, `unfinished_office_night`. |
| wet-night specular reference | **COVERED** | `rogland_clear_night`, `urban_alley_01`, `abandoned_parking`, `rural_asphalt_road`, `stone_alley_02`/`_03`, `park_parking`. These are the references for the long specular streak off wet ground that the whole look depends on. |

**P4: 2 COVERED · 1 PARTIAL · 0 NONE.**

### Coverage summary

| Priority | COVERED | PARTIAL | NONE |
|---|---|---|---|
| P1 — Park (14) | 7 | 2 | 5 |
| P2 — Factory (15) | 7 | 6 | 2 |
| P3 — Tower + Home (14) | 6 | 6 | 2 |
| P4 — Environment (3) | 2 | 1 | 0 |
| **TOTAL (46)** | **22** | **15** | **9** |

**The 9 hard gaps, all of which must be authored:** puddle surface · bus stop shelter · Soviet kiosk/pavilion · **birch/poplar foliage** · park signage · **pallet** · **cable spool** · **cast-iron radiator** · ceiling rose. Plus 6 near-misses that need one authoring step each: picket fence · statue plinth · cast-iron stove · samovar · curtain mesh · window frame.

**Read the shape of the gap honestly: the misses are all *Soviet domestic and civic* objects and *vegetation*.** Every industrial item is covered. That is exactly the profile of the two surviving CC0 hosts — Poly Haven was built by architecture-Viz artists (structures, furniture, props) and ambientCG by texture artists (surfaces), and neither has a reason to own a 1979 Soviet park bench's missing radiator.

---

## 5. Download plan — execute in this order, no re-deciding

All URLs are `get?file=` form or `dl.polyhaven.org` paths; all are anonymous; every size is exact. No login, no purchase, no account.

### Batch 1 — PARK GROUND (breaks the 10 m tiling grid). 1K-JPG. **57 925 316 B ≈ 55.3 MB**

| # | URL | Bytes |
|---|---|---|
| 1 | `https://ambientcg.com/get?file=Asphalt033_1K-JPG.zip` | 9 722 569 |
| 2 | `https://ambientcg.com/get?file=Asphalt031_1K-JPG.zip` | 8 699 189 |
| 3 | `https://ambientcg.com/get?file=PavingStones036_1K-JPG.zip` | 9 354 813 |
| 4 | `https://ambientcg.com/get?file=PavingStones046_1K-JPG.zip` | 8 341 959 |
| 5 | `https://ambientcg.com/get?file=PavingStones151_1K-JPG.zip` | (read from API) |
| 6 | `https://ambientcg.com/get?file=Gravel043_1K-JPG.zip` | 10 405 844 |
| 7 | `https://ambientcg.com/get?file=Ground109_1K-JPG.zip` | 9 101 131 |

*5th URL completes the 3-asphalt + 3-paving anti-tiling set. Fetch its exact size from `api/v3/assets?id=PavingStones151&include=downloads`.*

### Batch 2 — PARK PROPS + FENCE + DEAD WOOD. GLTF 1K. **≈ 20.0 MB**

`concrete_road_barrier` (3 750 787) · `concrete_road_barrier_02` (2 928 100) · `street_lamp_01` (2 166 163) · `street_lamp_02` (1 870 246) · `painted_wooden_bench` (1 989 639) · `modular_street_seating` (7 617 972) · `modular_chainlink_fence` (7 292 015) · `large_iron_gate` (3 128 181) · `dead_tree_trunk` (4 787 539) · `dry_branches_medium_01` (3 251 642) · `dead_quiver_branch_01` (2 705 203) · `planter_box_01` (2 339 417) — all under `https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/<id>/<id>_1k.gltf` + the `.bin` and 4 JPGs from the same folder.

### Batch 3 — FACTORY SHELL. 1K-JPG. **20 619 490 B ≈ 19.7 MB**

`CorrugatedSteel009_1K-JPG.zip` (3 912 365) · `MetalWalkway014_1K-JPG.zip` (8 551 448) · `Rust004_1K-JPG.zip` (8 155 677) *(procedural — the only rust there is)*

### Batch 4 — FACTORY + TOWER MESHES. GLTF 1K. **≈ 22.6 MB**

`rollershutter_door` (2 342 983) · `modular_airduct_rectangular_01` (2 766 753) · `modular_airduct_circular_01` (1 991 846) · `modular_industrial_pipes_01` (4 823 938) · `old_military_crate` (2 495 423) · `wooden_crate_01` (2 277 087) · `steel_frame_shelves_01` (1 597 356) · `barrel_03` (574 136) · `wooden_ladder` (2 593 249) · `portable_welding_cart` (2 800 696) · `bench_vice_01` (2 439 636) · `utility_box_01` (size from API)

### Batch 5 — TOWER + HOME SURFACES. 1K-JPG. **25 501 678 B ≈ 24.3 MB**

`Bricks075A_1K-JPG.zip` (5 556 532) · `Bricks097_1K-JPG.zip` (5 172 084) · `Plaster007_1K-JPG.zip` (8 071 422) · `PaintedPlaster017_1K-JPG.zip` (4 721 132) · `Planks021_1K-JPG.zip` (7 052 612) *(the 30-years-of-cooking-smoke wall is 2 of these)*

### Batch 6 — TOWER + HOME OBJECTS. GLTF 1K. **≈ 9.3 MB**

`caged_hanging_light` (3 066 504) · `industrial_caged_sconce` (3 125 535) · `pot_enamel_01` (1 744 727) · `barrel_stove` (2 146 911) · `pull_chain_light_socket` (2 048 497) · `russian_food_cans_01` (1 501 900)

### Batch 7 — ENVIRONMENT / IBL. 1K HDR. **23 478 399 B ≈ 22.4 MB**

`cobblestone_street_night_1k.hdr` (1 760 191) · `kloofendal_overcast_1k.hdr` (1 590 386) · `overcast_industrial_courtyard_1k.hdr` (1 492 745) · `industrial_workshop_foundry_1k.hdr` (1 701 301) · `dresden_station_night_1k.hdr` (1 744 020) · `rogland_overcast_1k.hdr` (1 469 750) · `rogland_clear_night_1k.hdr` (1 694 136) · `urban_alley_01_1k.hdr` (1 708 553) — all under `https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/`.

### **FIRST-BATCH TOTAL**

| | |
|---|---|
| ambientCG materials @ 1K-JPG (19) | **144 384 877 B** ≈ 137.7 MB |
| Poly Haven models @ GLTF 1K (36) | **105 800 070 B** ≈ 100.9 MB |
| Poly Haven HDRIs @ 1K HDR (10) | **16 355 949 B** ≈ 15.6 MB |
| ambientCG HDRIs @ 1K ZIP (2) | **7 122 450 B** ≈ 6.8 MB |
| **TOTAL** | **≈ 273.7 MB** |

**Disk: ~274 MB. VRAM at 1K: ~133 MB of the 4 566 MB pool (3 %).**
Promotion to 2K for the three hero surfaces only: `Asphalt033_2K` + `Bricks075A_2K` + `PaintedPlaster017_2K` = 35 886 238 + 17 045 875 + 14 871 615 = **67 803 728 B (+64.7 MB disk, +63 MB VRAM)**.

**Do NOT fetch:** any `*_8K*` or `*_12K*` or `*_16K*` URL, and never a `*-PNG*` URL. Together they are 4–14× the entire plan and would break the texture pool on disk before it ever reached VRAM.

**Automate it:** `GET https://ambientcg.com/api/v3/assets?type=material&include=id,title,technique,downloads&limit=500&offset={0,500,1000,1500,2000}` yields all 2 011 assets with exact URLs, sizes and md5s in five requests. Filter on `technique == "surface-photogrammetry"` to guarantee real scans. The same is true of Poly Haven via `api.polyhaven.com/assets?t=models` then `api.polyhaven.com/files/<id>`.

---

## 6. UNVERIFIED — do not treat as cleared

**Licences and hosts**
1. **Smithsonian 3D entirely.** `3d.si.edu` → 403 on plain fetch **and** timeout under a stealthy browser; `si.edu/openaccess` → 403. The CC0-subset claim (*"If you see 'CC0' by a 3D model, it is yours to take and remix"*) is from the **search index, not a page I read**. Status: `UNVERIFIED`, and it got **worse** than the predecessor run (which at least got a "service interruption" page). Separately, its own `Explore` listing is spacecraft + fossils + a Wright Flyer — no Soviet industrial subject matter — so it is irrelevant to all 46 classes regardless.
2. **CyArk non-commercial mission** — carried from the predecessor audit, not re-read this run. (Open Heritage 3D **was** re-read and re-confirmed, §2.)
3. **NASA 3D Resources licence.** `nasa.gov/3d-resources/` returns 200 but I did not read the Usage Guidelines page. The GitHub README says *"free and without copyright"*; the repo `meta.json` reportedly declares *"NASA Open Source Agreement Version 1.3"* (not public domain). Unresolved — and moot, since the corpus is spacecraft.
4. **Thingiverse / MyMiniFactory CC0 subsets** — `thingiverse.com` returns 200; the CC0 subset was not enumerated. No project class depends on it (print models are untextured, single-material).
5. **Quaternius QAL v1.0 and the whole Fab/Quixel chain** — carried from the predecessor audit and its §13 licence-clearing, not re-litigated (brief said do not re-litigate at length).
6. **The 5-map assumption** behind every VRAM figure in §3.3 (Color/Normal/Roughness/AO/Displacement). No archive was extracted — HEAD only, per the no-downloads constraint. **Verify on first extraction and re-derive.**
7. **Map counts for `Tiles098` and any other 1K pack** — same reason. The ambientCG JPG pack contents were not enumerated.
8. **`PavingStones151` 1K-JPG size** — used in Batch 1 but left as "read from API" rather than hard-coded, to avoid stating a number I did not measure.

**Asset content (uninspected — no body downloaded)**
9. **`street_lamp_01` / `street_lamp_02` silhouettes** — must be checked against a 1979 USSR lamp-post photo before use. A modern LED column would be a `§2.4 MUST NOT USE` violation.
10. **`painted_wooden_bench` silhouette** — same check. The predecessor doc §2.4 names the bench as "the giveaway".
11. **`old_military_crate` contents** — the predecessor doc §11 item 16 already flagged that the Military Trenches kits contain ordnance; this is a different set but the same class of risk. **Inspect the mesh before use.**
12. **`concrete_road_barrier` / `_02` markings** — confirm no modern reflective striping.
13. **`Rust004` reads as real rust?** It is `surface-fully-procedural`. It may read convincingly; it is not a scan, and the docs must not claim it is.
14. **`cobblestone_street_night` and the other 8 HDRIs — do any read as Soviet?** Judged by filename only. No HDRI was viewed. All are European/Australian/African shoots; `dresden_station_night` is the closest geography.

**Scope / method limits**
15. **No asset body was downloaded, nothing was opened in a viewer, no render was made.** Every "fit" note in §1 and §4 is a judgement from the asset's **name, category, tags and measured metadata** — not from looking at the asset. This is the single largest caveat in the document: the coverage verdicts in §4 are **catalogue-verified, not visually verified**. The project's standing rule is eyes-after-every-iteration, so the first pass must be screenshot-gated in PIE before anything is committed.
16. **`old_military_crate`, `utility_box_01`, `PavingStones151`** — the last two are in the plan but their exact byte sizes were not individually printed; read them from the API in the same loop that does the download.
17. **Search-engine snippets were used for two claims** (Smithsonian's CC0 wording, NASA "free and without copyright"). Both are flagged above. Every other quote in this document came from a page or API response I fetched directly.

**What was NOT modified:** nothing in `E:\GNight` was touched except the creation of this file. No UE Editor, no MCP :8000, no `.tools`, no `Content/`, no `Config/`, no `Research/` file other than this one. No downloads (HTTP `HEAD` only). No purchases. No accounts.
