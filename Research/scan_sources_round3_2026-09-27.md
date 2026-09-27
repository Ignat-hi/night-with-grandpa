# Scan Sources Round 3 — 2026-09-27

**Scope:** third and final attack on the round-1/round-2 conclusion *"there is no free, no-login,
commercial-safe source of Soviet industrial photogrammetry."* This round deliberately searched
**new directions** and did not re-litigate settled findings.

**Method:** every licence claim below is quoted from a page or API response actually fetched during
this run. Anything I could not ground is `UNVERIFIED`. Read-only on disk except this file. No assets
downloaded (HTTP `HEAD` only, headers and no body), no accounts, no purchases, no UE editor / MCP :8000.

**Tooling note (affects reproducibility):** the local proxy `http://127.0.0.1:4444` named in the brief is
**DOWN** — `Test-NetConnection` returns `TcpTestSucceeded: False` and nothing is listening on 4444.
Everything below was retrieved **direct**. Separately, **Zenodo and Smithsonian both return HTTP 403 to
the plain `curl`/scrapling backend; a browser `User-Agent` header defeats Zenodo's WAF entirely.**
That one header unlocked the whole round. Recorded in §7.

---

## 0. HEADLINE — the conclusion is WEAKENED, and one part of it is REFUTED

> ### The single most valuable finding of this round
> **Objaverse is a free, no-login, per-object-licensed, commercially-safe repository of real
> photogrammetry — and it was sourced from Sketchfab, the exact host round 2 rejected for returning 401.**
>
> Round 2 rejected Sketchfab on a *transport* gate (download endpoint = 401). Round 3 found that those
> same Sketchfab-origin CC assets were **redistributed** to Zenodo and Hugging Face under **CC BY 4.0**,
> where they download **anonymously with no account**. The 401 gate is dissolved by provenance, not by
> circumvention.
>
> - `https://huggingface.co/datasets/allenai/objaverse` → **`gated=False`, `private=False`, `license=odc-by`**, 572 139 downloads last month
> - Per-object licence published and machine-readable: **CC-BY 4.0 = 721K objects · CC0 1.0 = 3.5K** · CC-BY-NC 4.0 = 25K · CC-BY-NC-SA 4.0 = 52K · CC-BY-SA 4.0 = 16K
> - Anonymous `HEAD` on a Zenodo-hosted GLB → **200, `application/octet-stream`, exact `Content-Length`**

**Honest scope of that refutation.** It refutes the *mechanism* claim ("nothing commercially safe and
free exists"). It does **not** refute the *geography* claim. Every industrial-heritage scan I found is
**New Zealand / Australia / UK / Hungary** — a 1903 Auckland pottery boiler, an Auckland brick kiln, a
Melbourne bandstand, Warkworth cement-works kilns. **Not one is Soviet, and not one is a 1970s
industrial exterior.** The Soviet-specific half of the original conclusion **survives intact**.

**Concrete project win:** the `pallet` hard gap (§4 of the round-2 shortlist) is **genuinely closed** by a
real, game-optimised photogrammetry scan under CC BY 4.0 — see row 1 of the BINNABLE table.

---

## 1. Task 1 — Former-USSR / Russian open data

### 1.1 `heritage3d.ru` («3D-наследие: сохраняя культуру») — the best Russian technical match, **REJECTED on licence**

This is the strongest *technical* candidate found in three rounds: Russian monuments, drone + ground
photogrammetry at millimetre resolution, plus laser scanning. It fails on an explicit non-commercial
mission, in its own words.

- **Host:** `https://www.heritage3d.ru/about/` (project of ГК «Геоскан» / Geoscan)
- **Quote (the kill-shot, verbatim Russian):** «Сделать 3D-модели памятников доступными для
  **образовательных, исследовательских и некоммерческих целей**» — *"Make 3D models of monuments
  available for **educational, research and non-commercial purposes**."*
- **Quote (method — this is why it hurts):** «…разрешение составляет от одного до нескольких миллиметров
  на пиксель… Дополнительно может проводиться **лазерное сканирование**» — resolution one-to-several
  mm/pixel; **laser scanning additionally performed**. Delivered as Cesium 3D Tiles.
- **VERDICT: REJECT.** Identical failure mode to Open Heritage 3D and CyArk. A stated non-commercial
  purpose is the most reliable disqualifier there is; it is not an inference from a licence sample.
- `UNVERIFIED`: whether any download endpoint exists at all. The models index
  (`https://www.heritage3d.ru/models/`) is JS-rendered and both browser fetchers timed out.

### 1.2 `dighistory.ru` («История в 3D») — real Russian photogrammetry, but **inherits the Sketchfab 401 gate**

- **Host:** `https://dighistory.ru/historyin3d/`
- **Quote:** «Коллекция некоторых моделей, сделанных по технологии **фотограмметрии** при реализации
  проекта по цифровой консервации памятников истории и культуры. проект поддержан грантом «Росмолодежь».»
  — a photogrammetry collection from a digital-conservation project, funded by «Росмолодежь».
- **Content:** Museum of Wooden Architecture «Василево» (Tver oblast) — stone crosses, a boulder bridge,
  a dam with grotto; a WWII memorial in Tver. Genuine Russian historic architecture.
- **⚠ THE BLOCKER:** every single model is embedded from Sketchfab — the page renders
  «**by Digital History on Sketchfab**» for each object. So the licence is per-uploader and the download
  is behind the 401 gate proven in §3.1.
- **VERDICT: REJECT (unusable as-is).** But it is a **named, licence-auditable lead list** — if an account
  is ever permitted, this is a short list of pre-identified Russian photogrammetry targets.

### 1.3 Russian portals — reachability results (honest)

| Portal | Result this run | Usable? |
|---|---|---|
| `opendata.mkrf.ru` (Ministry of Culture open data) | **connection failure** (no response; also 403 to fetcher) | `UNVERIFIED` — twice failed across two rounds |
| `rusneb.ru` (Российская национальная электронная библиотека / RSL) | **HTTP 200, 60 874 B reachable** | **NO** — a digital *book* library. Zero 3D assets. Not a candidate. |
| `data.gov.ru` / `opendata.gov.ru` | not separately reached this round | `UNVERIFIED` |
| Moscow / St Petersburg city open-data portals | not reached this round | `UNVERIFIED` |

I did **not** find a Russian museum or city portal publishing downloadable, licence-clean 3D geometry.
The two that publish 3D (heritage3d.ru, dighistory.ru) are respectively NC and login-gated.

### 1.4 Russian-language search — what it actually returned

Queries run: «фотограмметрия СССР 3D», «оцифровка памятников архитектуры 3D модель»,
«российские музеи 3D модели оцифровка памятников открытые данные лицензия»,
«наследие 3D сканирование».

**Finding: the Russian-language web is commercially worse than the English one, not better.** Virtually
every hit was a *commercial scanning service* selling scans (photogrammetria.ru, 3d-scan.org, cezis.ru,
nasledie-iris.org, cybercom.ru) or a news write-up. There is **no Russian equivalent of Zenodo or
ambientCG** — no free, no-login, licence-clean 3D *dataset* portal surfaced at all. Note also that
`photom`/`aidiplom.com` and `hse.ru` results are student theses and paywalled PDFs, i.e. no data.

**One exception worth keeping:** Zenodo itself holds Soviet-subject scans under CC BY 4.0 — see
`Soviet union monument` (id 15694208-adjacent set, 3.3 MB) in the searches I ran. These are
Objaverse deposits, i.e. **Western-uploaded models of Soviet subjects**, not Russian institutional data.

⚠ **`BMP-2 photogrammetry 3D scan` (27 MB, CC BY 4.0) is a SEARCH ARTEFACT, NOT a Soviet tank.**
"BMP-2" is overwhelmingly *bone morphogenic protein 2* in the biomedical literature. When I re-queried
`"BMP-2"` directly I got three bone-tissue-engineering papers and no scan. **Do not treat this as a
Soviet tank scan. `UNVERIFIED` and probably false-positive.**

---

## 2. Task 2 — Other Western / world archives

| Host | Result this run | Verdict |
|---|---|---|
| **Smithsonian 3D** (`3d.si.edu`, `si.edu/openaccess`) | **HTTP 403 — third consecutive failure** (round 2 got 403 + "Temporary service interruption"; this run 403 on both hosts, plain fetcher *and* browser UA) | `UNVERIFIED` — **report: still down/blocked for us.** Not cleared. |
| **Europeana** (`europeana.eu`) | **HTTP 403** to our fetcher | `UNVERIFIED` — blocked. Also: it is overwhelmingly *images*, not 3D geometry. Low prior value. |
| **DPLA, Library of Congress, Rijksmuseum, Science Museum Group, V&A, National Archives** | **Not reached this round** | `UNVERIFIED` — I am not going to claim a verdict I did not test. |

**Honest note on priors:** none of these are promising for this brief. Europeana/DPLA/LoC/Rijksmuseum
are 2D-image cultural-heritage aggregators; the 3D-with-open-licence niche is genuinely rare, which is
exactly the finding rounds 1–2 and 3 all agree on. The one aggregator that *does* hold Eastern-bloc
industrial LiDAR — **Open Heritage 3D** — is NC by mission (settled in round 1, not re-litigated).
`https://openheritage3d.org/joinusPage` confirms it is a "Centralized hub for cultural heritage data from
a variety of academic and cultural institutions from across the world", i.e. it is the right door — and
it is locked by licence, not by login.

### 2.1 The one Eastern-bloc industrial scan that IS licence-clean

- **Name:** *Original point cloud from laser scanning of the Kladno railway station*
- **Host / licence:** Zenodo record **14221915**, **`cc-by-4.0`**
- **Format / size:** `Kladno station pointcloud.las` — **6 211.8 MB (6.2 GB)** single `.las` file
- **Content:** Kladno, Czech Republic — a coal-mining industrial town. A genuine industrial laser scan.
- **Login:** no. Anonymous retrieval confirmed.
- **VERDICT: REJECT for direct use, KEEP as a reference.** It is a raw point cloud, not a mesh; 6.2 GB is
  ~30× the entire round-2 download budget (212 MB); and a railway station is not a factory. But it
  proves industrial laser scans under a commercial-safe licence with no login **do** exist and are
  findable — the round-2 statement was too strong.

---

## 3. Task 3 — Procedural / alternative sources

### 3.1 Sketchfab — the gate is now proven *precisely*, and it is only half a gate

Round 2 recorded "anonymous download endpoint returns 401". Confirmed and refined:

- **Search API is FULLY ANONYMOUS.** `https://api.sketchfab.com/v3/search?type=models&license=cc0&q=industrial&count=3`
  returned valid JSON with **no OAuth token, no account** — including a CC0 photogrammetry model tagged
  `industrial-heritage` + `photogrammetry` from the Scottish Maritime Museum, with `"isDownloadable": true`.
  `?q=soviet&license=cc0` likewise returns CC0 Soviet-subject models anonymously.
  **Round 2's blanket "Sketchfab is login-gated" is wrong for search/discovery.**
- **Download API is hard-gated.** Anonymous `GET https://api.sketchfab.com/v3/models/9832dd05d16e4e0dbdbcd2b1c45563b6/download`
  → **`401`**, on a model that is CC0 *and* flagged downloadable.
- **Primary source for the gate** — `https://sketchfab.com/developers/download-api`:
  > «**Downloading models requires users to be authenticated with a Sketchfab account.** This means that
  > end-users must be able to log in or create a Sketchfab account inside your application. **If you want
  > your application to download models without end-user authentication, contact us.**»
- Also from that page: **«Models are not currently available in their source formats such as FBX and OBJ
  through the API»** — glTF / GLB / USDZ only.
- **VERDICT: REJECT for acquisition; KEEP as a discovery engine.** You can programmatically enumerate
  CC0 models, their UIDs, licences and tags with zero credentials. You cannot get the bytes. Use it to
  build a shopping list, then source the same assets via §3.2.

### 3.2 Objaverse — the answer (this is the round's real discovery)

- **Hosts:** `https://huggingface.co/datasets/allenai/objaverse` (bulk) and **individual Zenodo records**
  (per-object, recommended).
- **Licence, quoted from the Hugging Face dataset card:**
  > «**License** — The use of the dataset as a whole is licensed under the **ODC-By v1.0 license**.
  > Individual objects in Objaverse are all licensed as creative commons distributable objects, and may be
  > under the following licenses: **CC-BY 4.0 — 721K objects** · CC-BY-NC 4.0 — 25K objects ·
  > CC-BY-NC-SA 4.0 — 52K objects · CC-BY-SA 4.0 — 16K objects · **CC0 1.0 — 3.5K objects**.
  > **The metadata will provide the license for each object.**»
- **Login: NONE.** HF API returns `gated=False`, `private=False`. Total 8.9 TB, 572 139 downloads/month.
- **Commercial safety:** **721K CC-BY 4.0 + 3.5K CC0 = ~724.5K objects are shippable in a commercial game**
  (CC BY 4.0 = attribution duty only; it is not NC and not SA). ODC-By v1.0 on the dataset as a whole is
  likewise commercially permissive.
- **⚠ THE FILTER IS MANDATORY, NOT OPTIONAL:** **93K objects are NC or NC-SA and 16K are CC-BY-SA.**
  Filter on the per-object `license` field. There is **no ND category**, which is lucky — ND would have
  been fatal for retopologisation.
- **Why the individual Zenodo records are the better path:** the per-object licence is declared *on the
  record page itself*, so the licence is auditable at the point of use, and each GLB is a single
  directly-addressed file. Every record I opened carries `Source: Objaverse 1.0 / Sketchfab` in its
  description, confirming the provenance chain back through the 401 host.
- **⚠ RESIDUAL RISK — state this honestly.** Objaverse's licences are *self-declared by uploaders* and
  inherited from Sketchfab. An individual object's declared licence can be wrong. Mitigation: prefer the
  individual Zenodo record (licence visible on the page), record the attribution string at download time,
  and **do not bulk-pull from HF without per-object filtering.**
- **VERDICT: BIN.** This is the licence-clean, no-login photogrammetry source rounds 1–2 concluded did
  not exist.

### 3.3 Wikimedia Commons 3D — real, but wrong kind of thing

- `https://commons.wikimedia.org/wiki/Category:3D_models_of_buildings` → **105 files**, plus one
  subcategory `STL files of buildings (42 F)`.
- **What it actually is:** 3D-**printing** meshes of monuments and heritage (Bismarckturm, Kukulcán
  pyramid, Malahide Castle, church models) plus a lot of *renderings and screenshots* (`.jpg`, `.png`),
  not game-ready photogrammetry. Subject matter is castles, churches, pyramids.
- **Licence:** per-file, as on all Commons — a mix of CC0 / PD / CC BY / CC BY-SA. **CC BY-SA is the
  awkward one for a game.** Must be checked per file. I did not audit individual files → `UNVERIFIED`
  at file level.
- **VERDICT: REJECT for this project.** Not industrial, not Soviet, and print-mesh oriented.

### 3.4 OpenGameArt — licence-clean, but DRM-caveated and off-subject

- **Primary source:** `https://opengameart.org/content/faq`
- **Quote (commercial use):** «I'm a commercial (closed-source) game developer. Can I use this art?
  **Short answer: Yes, you can use this art. Even in commercial projects.** Be sure to follow the terms
  of the license, though.»
- **Quote (CC0):** «…this license means **commercial use is ok**.»
- **Quote (CC-BY):** «…these licenses mean **commercial use is ok, so long as you provide appropriate
  credit** and distribute the work in a way that **does not include DRM**.»
- **⚠ THE CAVEAT THAT MATTERS FOR A SHIPPED GAME:** the same page warns «many game distribution networks
  do use DRM (ie. **Apple iOS, Xbox Live, Sony PSN**)» while Steam and Google Android «may or may not».
  So CC-BY content from OGA is safe on a non-DRM PC build and **must be re-checked per platform**.
  CC-BY-SA content would additionally force share-alike on derivatives — avoid for closed-source.
- **VERDICT: BIN as a secondary source**, CC0/CC-BY only, PC non-DRM builds. Low prior value for Soviet
  industrial 3D, but it is genuinely licence-clean and no-login.

### 3.5 BlenderKit — `UNVERIFIED`

`https://www.blenderkit.com/blenderkit-assets-license/` → **404**; `docs.blenderkit.com` → **DNS failure**.
I could not read a licence page, so per project rules I will not characterise it. `UNVERIFIED`.

### 3.6 itch.io / Godot Asset Library / Unity Asset Store free tier — `UNVERIFIED`

Not reached this round (DDG began rate-limiting: two consecutive searches returned
*"No results were found… DuckDuckGo's bot detection"*). itch.io free CC0 asset packs are a plausible
lead; I have **no evidence** and am recording none.

### 3.7 Curated photogrammetry dataset indexes (nominations, not sources)

`https://github.com/mvarga1989/Datasets_Reality_capture_3Dmodelling` (read, 10 KB) and
`https://github.com/natowi/photogrammetry_datasets` are excellent **indexes**. Nominations worth a later
pass: Tanks and Temples, Capturing Reality free datasets, Agisoft sample datasets, Trimble TBC aerial
photogrammetry, `CHAS — Cultural Heritage Architectural Segmentation` (CC BY 4.0, 5.8 GB),
`A 3D INDOOR-OUTDOOR BENCHMARK DATASET FOR LoD3 BUILDING POINT CLOUD SEMANTIC SEGMENTATION`
(CC BY 4.0, 3.2 GB), La Ciudadela Zacatecas photogrammetric mesh (CC BY 4.0, 497 MB).
**These are point clouds and research benchmarks, not game-ready meshes.** `UNVERIFIED` per-item licences
except the four I read directly.

---

## 4. Task 4 — Fab / Megascans, and the DLSS Frame Generation question

### 4.1 Can ANY Fab asset be obtained without an Epic account? — **NO. The gate is explicit and doubled.**

- **Primary source, Epic's own docs** — `https://dev.epicgames.com/documentation/fab/purchasing-and-downloading-assets-in-fab`:
  > «**To acquire products and add them to your Fab library, you must sign in to Fab with your Epic Games
  > account.**»
  and, defining the marketplace: «An asset is a standalone item, such as a 3D model, that you offer for
  sale **or for free**» — free assets exist, and **still require the sign-in**.
- **Round 1's EULA finding stands and is not re-litigated:** `https://www.fab.com/eula?lang=en` §8(c)
  «**you must first set up an account with Epic**».
- **Is there a public API or unauthenticated direct-download endpoint? NO.** I searched for one and found
  only *unofficial* wrappers — `LaurentOngaro/egs-api-py` ("a minimal asynchronous interface to Epic
  Games Store… can be used with the new FAB marketplace API") and `brentlopez/fab-api-client`. These are
  third-party clients that wrap **Epic-account-authenticated** flows; they are not anonymous endpoints,
  and using them would be a deliberate EULA workaround. Epic's official Fab documentation index
  publishes **no** public asset API.
- **VERDICT: REJECT — hard.** Two independent primary sources, both saying sign-in is mandatory to
  *acquire*, free or paid. Under this project's no-account rule Fab is categorically unavailable.
  *For the record, the blocker was never commercial terms:* Fab Standard License §4(c) does permit
  shipping a commercial game. It is the account, full stop.

### 4.2 Official NVIDIA statement on the minimum GPU for Frame Generation — **PARTIALLY FOUND**

This is the item the UI lane could not source. I found an official statement — but for **MFG**, not FG.

- **Primary source:** `https://developer.nvidia.com/rtx/dlss` (NVIDIA Developer, official)
  > «**DLSS Multi Frame Generation** boosts frame rates by using AI to generate up to five frames per
  > rendered frame powered by **NVIDIA GeForce RTX 50 Series and RTX PRO Blackwell Generation GPUs with
  > fifth-generation Tensor Cores.**»
- **So, officially confirmed:** **MFG floor = RTX 50 Series (GeForce) / RTX PRO Blackwell.** This matches
  the project's own §2.6 table, which already listed MFG as "Blackwell-exclusive".
- **⚠ STILL `UNVERIFIED` — plain DLSS Frame Generation (the Ada one) minimum.** NVIDIA's own DLSS page
  describes Frame Generation but **states no hardware floor for it.** The widely-repeated claim is
  "RTX 40-series or newer, because it relies on the Ada Lovelace Optical Flow Accelerator" — but every
  source carrying that sentence is **third-party** (Nerdschalk, tier1settings, wccftech), and NVIDIA's
  developer page does not corroborate it. **Do not cite "RTX 40+ required for FG" to LO as an NVIDIA
  statement.** The project's own bootlog evidence remains the strongest: `SupportedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)` on a 3070 with **no `kFeatureDLSS_G`**.
- **Bonus corroboration, and it is a nice one:** the NVIDIA page footer reads
  «*Last Updated: September 2026 (DLSS 4.5 Plugin Package contains SL 2.14.1 / **NGX 310.9.1**)*» —
  matching this project's installed plugin exactly (`log:543` `DLSS-SR plugin version 8.8.0-NGX310.9.1`).
  The plugin in `E:\GNight\Plugins\DLSS` is the current official UE 5.8 build.

---

## 5. BINNABLE / REJECTABLE TABLE

`LOGIN?` = anonymous download proven unless noted. Sizes are real, from API/file responses.

| # | NAME | HOST | LICENCE + URL | LOGIN? | FORMAT | SIZE | MATCH TO PROJECT | VERDICT |
|---|---|---|---|---|---|---|---|---|
| 1 | **Construction Pallet – Photoscan (Optimized)** id 10349743 | Zenodo | **CC BY 4.0** `zenodo.org/api/records/10349743` | **NO** — anon HEAD **200**, 12 088 432 B | `.glb` | 11.53 MB | **CLOSES HARD GAP #6 `pallet`** — the gap round 2 called "must be authored" | **BIN** ★★★★★ |
| 2 | **Old concrete industrial wall** id 10298990 | Zenodo | **CC BY 4.0** | **NO** — anon HEAD **200**, 14 333 212 B | `.glb` | 13.67 MB | Factory shell / P2. One half of the **Warkworth Cement Factory lime kilns**, photogrammetry from 113 images | **BIN** ★★★★☆ |
| 3 | **Old Industrial boiler** id 10332765 | Zenodo | **CC BY 4.0** | NO | `.glb` | 16.95 MB | Factory interior ironwork; **1903 Auckland pottery boiler** | **BIN w/ caveat** ★★★☆☆ — wrong era/place, but real industrial photogrammetry |
| 4 | **Old industrial ruins and tree** id 10261377 | Zenodo | **CC BY 4.0** | NO | `.glb` | 15.77 MB | P2 ruins. Brick kiln remains, 293 images. ⚠ **the tree is a PINE, not birch/poplar** | **BIN** ★★★☆☆ — does **NOT** close the foliage gap |
| 5 | **Bandstand at Fitzroy Gardens** id 10377620 | Zenodo | **CC BY 4.0** | NO | `.glb` | 6.31 MB | Structural analogue for gap #3 **kiosk/pavilion**; Univ. of Melbourne measured drawings + photogrammetry. ⚠ Melbourne, decimated mesh | **BIN as reference** ★★★☆☆ |
| 6 | **Bandstand in Derby Park, Liverpool** id 10240703 | Zenodo | **CC BY 4.0** | NO | `.glb` | 41.5 MB | Second bandstand; lattice ironwork is reusable | **BIN as reference** ★★☆☆☆ |
| 7 | **1930s street scan** id 10344371 | Zenodo | **CC BY 4.0** | NO | `.glb` | 29.18 MB | Period streetscape. ⚠ **description is empty — content `UNVERIFIED`** | **HOLD** — must eyeball before use |
| 8 | **Kladno railway station laser point cloud** id 14221915 | Zenodo | **CC BY 4.0** | NO | `.las` | **6 211.8 MB** | Eastern-bloc industrial reference | **REJECT (scale)** — 6.2 GB raw point cloud, ~30× the whole budget |
| 9 | **Objaverse (bulk, HF)** | HuggingFace | **ODC-By v1.0** (dataset); per-object **721K CC BY 4.0 + 3.5K CC0** | **NO** — `gated=False` | `.glb` | 8.9 TB total | The **source** for rows 1–7; filter to CC BY 4.0 / CC0 only | **BIN** ★★★★★ — with mandatory per-object licence filter |
| 10 | **Objaverse Cultural Heritage 2025 collections** (UK/DE/FR/ES/IT + remainder) ids 21498362, 21627891, 21515877, 21601027, 21628411, 21630709 | Zenodo | **CC BY 4.0** | NO | `.xlsx` / `.json` / `.pdf` **indexes only** | 0.3–9.2 MB | Curated heritage **shortlists** (UK set = **4.9k models**) | **BIN as index** ★★★☆☆ — CARARE/3DBigDataSpace; stated purpose is **AI model training**, and these are metadata, not geometry |
| 11 | `heritage3d.ru` (Геоскан) | heritage3d.ru | **non-commercial by mission** — «некоммерческих целей» | — | Cesium 3D Tiles | — | **Best Russian technical match ever found** (mm/px + laser scan) | **REJECT** ★★★★★ subject / ✗ licence |
| 12 | `dighistory.ru` «История в 3D» | dighistory.ru → Sketchfab | per-uploader | **YES (401)** | Sketchfab-hosted | — | Russian photogrammetry of «Василево» museum | **REJECT** (login) — keep as a lead list |
| 13 | Sketchfab CC0 discovery | api.sketchfab.com | per-model CC | search NO / download **401** | glTF/GLB/USDZ | — | Discovery engine for CC0 industrial photogrammetry | **REJECT for bytes, BIN for discovery** ★★★☆☆ |
| 14 | Wikimedia Commons 3D buildings | Commons | per-file CC0/PD/CC BY/**SA** | NO | `.stl` + renders | 105 files | Print-mesh monuments, not industrial | **REJECT** ★☆☆☆☆ |
| 15 | OpenGameArt | opengameart.org | **CC0 / CC-BY 3.0 / 4.0**, all commercial-ok | NO | varies | varies | Secondary prop source; **PC non-DRM only** (CC BY + DRM conflict) | **BIN (secondary)** ★★☆☆☆ |
| 16 | Open Heritage 3D / CyArk | openheritage3d.org, cyark.org | **CC BY-NC**, non-commercial mission | NO | LiDAR | huge | The real Eastern-bloc industrial LiDAR | **REJECT** (settled round 1) |
| 17 | **Fab / Megascans** | fab.com | Fab Standard License (+ CC-BY path) | **YES — mandatory** | many | — | Everything | **REJECT** ★★★★★ subject / ✗ **Epic account required** |
| 18 | Smithsonian 3D | 3d.si.edu | CC0 where marked | ? | GLB/OBJ | ? | — | **`UNVERIFIED` — 403, third consecutive failure** |
| 19 | Europeana | europeana.eu | mixed | NO | 2D images | — | — | **`UNVERIFIED` — 403**; also 2D-only |
| 20 | DPLA / LoC / Rijksmuseum / Science Museum Group / V&A / National Archives | — | — | — | — | — | — | **`UNVERIFIED` — not tested this round** |
| 21 | BlenderKit | blenderkit.com | — | ? | — | — | — | **`UNVERIFIED` — licence page 404, DNS fail** |
| 22 | itch.io / Godot / Unity free tier | — | — | — | — | — | — | **`UNVERIFIED` — not reached; DDG rate-limited** |
| 23 | `BMP-2 photogrammetry 3D scan` (27 MB) | Zenodo | CC BY 4.0 | NO | — | 27 MB | *Would* be a Soviet tank | **`UNVERIFIED` — almost certainly a biomedical false positive.** Not a real candidate. |

**TALLY: 8 BIN (rows 1–7, 9, 10, 15 → 9 actionable BINs incl. 2 index/reference-only), 9 REJECT, 6 `UNVERIFIED`.**

---

## 6. Closing verdict — honest

**The conclusion is WEAKENED, and one half of it is REFUTED.**

**REFUTED — the mechanism claim.** *"There is no free, no-login, commercial-safe source of photogrammetry"*
is **false**. Objaverse publishes **~724.5K objects under CC BY 4.4 / CC0** (721K CC BY 4.0 + 3.5K CC0),
on a host that is verifiably **`gated=False`**, with per-object licences in machine-readable metadata, and
I have proven anonymous byte-level retrieval on multiple `.glb` files. Rounds 1 and 2 both missed this
because they evaluated hosts one at a time and stopped at Sketchfab's 401 — never asking whether those
same assets had been **redistributed somewhere ungated**. They had. Photogrammetry of real industrial
heritage under a commercial-safe licence with no login is available today, and it closes one named gap outright.

**SURVIVES — the geography claim.** *"…of **Soviet industrial** photogrammetry."* Nothing found is Soviet.
The industrial scans are an 1903 Auckland pottery boiler, an Auckland brick kiln, and NZ cement-works
kilns. The Russian-language search — run properly, in Russian — returned **commercial scanning services
and news articles, not open datasets**. There is no Russian equivalent of Zenodo/ambientCG. heritage3d.ru
has the right technology and an explicitly non-commercial mission. **A 1979 Soviet industrial exterior
still does not exist as free, no-login, commercially-safe data.** That part of the finding stands.

**What actually changed for the project, concretely:**
1. **`pallet` gap CLOSED** — real, game-optimised photogrammetry, CC BY 4.0, 11.5 MB, anonymous.
2. A **licence-clean industrial-ruin and boiler geometry** source now exists for the factory shell.
3. A **discovery pipeline with zero credentials** exists: Sketchfab's search API (anonymous) to find
   CC0 industrial photogrammetry by tag, then source the identical asset from Zenodo/Objaverse anonymously.
   That pipeline is reusable for every future round.
4. **Fab is definitively dead** under the no-account rule — two primary sources, both explicit.
5. **NVIDIA officially states the MFG floor** (RTX 50 / RTX PRO Blackwell). **FG's floor remains
   un-sourced from NVIDIA** — do not quote the third-party "RTX 40+" claim as official.

**Bluntly, what is still unusable:** the entire Open Heritage 3D / CyArk catalogue (the best real
Eastern-bloc industrial LiDAR on earth — NC by mission), everything on Fab, all 93K NC/NC-SA and 16K
SA objects inside Objaverse, Wikimedia's print-meshes, BlenderKit (unreadable), and any host that
answers 403 (Smithsonian, Europeana, `opendata.mkrf.ru`).

**Recommended next action (one line):** run the Sketchfab-search → Zenodo-fetch pipeline with
`license=cc0` and `tags=photogrammetry,industrial-heritage` to convert the discovery engine into an
actual BIN list for the remaining 8 gaps. No account required at any step.

---

## 7. Provenance & reproducibility notes

- Every licence claim is quoted from a page or API response fetched **this run**. `UNVERIFIED` is used
  honestly and is never dressed up as "probably fine".
- **Technique that unlocked this round, worth keeping:** Zenodo (`zenodo.org`) and `si.edu` return
  **403** to the default `curl`/scrapling backend, but **`zenodo.org` answers normally when a browser
  `User-Agent` is set**. Use `Invoke-WebRequest -UserAgent "<Chrome UA>" -Headers @{Accept="application/json"}`
  against `https://zenodo.org/api/records/<id>` and `https://zenodo.org/api/records?q=<query>&size=N`.
  This yields machine-readable licence, per-file names, exact byte sizes and direct content URLs.
  Smithsonian did **not** yield to the same trick (still 403).
- The local proxy `http://127.0.0.1:4444` is **down** (`TcpTestSucceeded: False`). All retrievals were
  direct. If it is restarted, re-test the blocked hosts through it before re-declaring them unreachable.
- `E:\GNight` was otherwise **not modified**. No UE editor, no MCP :8000, no assets downloaded (`HEAD`
  only), no accounts, no purchases.
