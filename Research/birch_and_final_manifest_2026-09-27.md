# Birch verdict + final consolidated download manifest — 2026-09-27

> **Lane:** mandatory web-verification. **Read-only** on the local machine except this file and `$env:TEMP` scratch.
> **Unreal Editor, MCP:8000, Blender, REAPER: never contacted.** No account created, no login, no purchase,
> no asset-body download. Only HEAD / metadata / record-API / shard-metadata requests.
>
> **Proxy `127.0.0.1:4444` confirmed DOWN** — `Test-NetConnection … -Port 4444` → `False`. All traffic direct.
> **Tooling note, measured this session:** `scrapling_bulk_get` / `scrapling_make_request` **timed out** on
> Zenodo (MCP `-32001`), and `ddg-search_fetch_content` got **HTTP 403** because it sends no browser UA.
> Every successful call below went through `curl.exe` **with a browser `User-Agent`**, which is what defeats
> Zenodo's WAF. That is the only working recipe on this box.
>
> **Scope note:** this file does **not** re-litigate the two prior rounds
> (`scan_sources_round4_2026-09-27.md`, `objaverse_candidates_verified_2026-09-27.md`). It closes the
> attribution TODO on the six trunk records, re-HEADs the nine, re-searches birch from a **third** corpus,
> and builds the consolidated manifest.

---

## 0. Headline verdict

| # | Question | Verdict |
|---|---|---|
| 1 | Birch — is there a birch tree asset? | **CLOSED on existence + licence, BLOCKED on retrieval.** Five CC BY birch trunks exist on Sketchfab. Zenodo/Objaverse genuinely have none. Fetching needs a Sketchfab token, which this lane is forbidden to create. |
| 2 | Are the six Zenodo "trunk" records birch? | **NO — zero of six.** One is explicitly a **pear**, one is a **rabbit sculpture**, one is a **1.41 m stump** with the bark **deliberately cut away**, one is a **21.9 m whole tree**, one has **no usable bounding box**. |
| 3 | Is trunk-scan + authored birch crown a legitimate assembly? | **NO with any of the six.** **YES with a real CC BY birch trunk.** |
| 4 | Are the 9 Objaverse records still live? | **YES — 9/9 byte-exact, 0 drift, 0 licence change, 0 creator change, all `access_right=open`.** |
| 5 | Should the ambientCG 2K set (67,803,728 B) be fetched? | **NO — do not fetch.** The evidence gate is now met and it says 1K is not the problem. |
| 6 | Puddle? | **Structurally impossible — confirmed. Close permanently.** |

---

## 1. The six Zenodo "trunk" records — attribution TODO now closed

The prior round listed six records as "closable birch candidates" and explicitly **did not read their
`creators` field**. That is now done. Method: `GET https://zenodo.org/api/records/<id>` with a browser UA,
serially, 1–2 s apart, plus a 1 MiB `Range` slice of each `.glb` to read the glTF JSON chunk.

**First, a hard fact about the API:** Zenodo exposes **no geometry counts**. Verified by dumping every
field name and regexing the whole response body:

```
top-level record keys: created, modified, id, conceptrecid, doi, conceptdoi, doi_url, metadata,
                       title, links, updated, recid, revision, files, swh, owners, status, stats,
                       state, submitted
metadata keys        : title, doi, publication_date, description, access_right, creators,
                       resource_type, license, communities, relations

regex 'faceCount|vertexCount|triangleCount|polyCount|face_count' over the full body -> NO MATCH
```

So `faceCount` / `vertexCount` in the table below are **mine, read from the GLB header**, not Zenodo's.

| id | Title (verbatim) | Creator | Licence | `.glb` bytes | tris | verts | **Species — what it actually is** |
|---|---|---|---|---:|---:|---:|---|
| `10377361` | old pear tree trunk | **philipweb** | `cc-by-4.0` | **76,257,156** | not read | not read | **PEAR (`Pyrus`). Description: "200 jear old trunk of a pear tree in Germany. Photogrammetric scan, edited in metashape and blender."** ❌ wrong species, 76 MB |
| `10270293` | Photoscanned Tree Trunk | **parallaxphotogrammetry** | `cc-by-4.0` | 2,444,152 | 36,215 | 22,636 | **NOT STATED.** Desc: "FLAWLESS retopologized photoscan … FULLY retextured … 4 LoD Levels … 100% game ready … 18.000 vertices (LoD 0)" |
| `10355649` | Rabbit on a tree trunk Photogrammetry Scan | **mrkams1** | `cc-by-4.0` | 8,601,912 | not read | not read | **NOT A TREE.** Desc: "3D scan of a rabbit on tree trunk **sculpture** from Heartwood forest … Free to use in your projects but **pls credit me and the sculptor**." ❌ |
| `10329532` | Boston Commons Tree Scan | **tadashi** | `cc-by-4.0` | 21,570,104 | 559,342 | 371,307 | **NOT STATED.** Desc: "Tree with unique compartmentalization wound, found in the local Boston Commons park." **Whole tree, not a trunk.** |
| `10235510` | Tree trunk with surveyor mark | **b_nealie** | `cc-by-4.0` | 10,294,028 | 263,307 | 196,836 | **NOT STATED**, but see note ⚠. Desc: "A 19th century surveyor **chopped bark from one side** of this tree … Near Gulgong, NSW, Australia." |
| `10230713` | Tree Stump - Canon photogrammetry scan | **vrchris** | `cc-by-4.0` | 21,500,196 | 568,757 | 428,374 | **NOT STATED.** A **stump**, not a trunk. Desc: "Photos taken with Canon Powershot G9 X" |

**Species-word audit — machine-checked, not eyeballed.** Regex `birch|betula|береза|betulin|poplar|pear|eucalypt|pine|oak|willow|aspen|species` over each full record body:

```
10377361  ->  pear          <-- the ONLY species word anywhere in all six
10270293  ->  (no species word)
10329532  ->  (no species word)
10235510  ->  (no species word)
10230713  ->  (no species word)
```

⚠ **Honest note on `10235510`:** the species is not stated, but the location is **Gulgong, New South Wales,
Australia** — eucalyptus country. A *Betula* does not occur in the wild in Australia. I am **not** asserting it
is a eucalypt (that would be an inference, not a quote); I am recording that a birch reading is
**implausible on geographic grounds**, and that the asset's defining feature is that its bark has been
**cut away**.

**Bounding boxes (GLB `POSITION` accessor min/max, raw file units):**

| id | X | Y | Z | Reading |
|---|---:|---:|---:|---|
| `10270293` | 2 | 2 | 2 | ⚠ **unusable.** The only `VEC3` accessor with min/max in the whole file is a unit cube `(-1,-1,-1)..(1,1,1)`. The `POSITION` accessors declare no min/max, so **scale cannot be determined from the header at all** — despite the "drag and drop into your engine" claim. |
| `10329532` | 1461.199 | 2189.295 | 1952.723 | cm → ~14.6 × **21.9** × 19.5 m. A **whole mature tree with canopy**, not a trunk. |
| `10235510` | 972.612 | 540.782 | 1000 | cm → ~9.7 × 5.4 × 10 m, lying on its side. |
| `10230713` | 1000 | 141.442 | 835.84 | cm → 10 m × **1.41 m tall** × 8.4 m. The 10 m is the captured **ground patch**; the tree itself is a **1.41 m stump**. No trunk height exists. |

**Answer to "what species is the trunk actually is":** for four of six, **it is not stated anywhere, and I am
not going to guess.** The one record that does state a species states **pear**, not birch.

---

## 2. Is a bare trunk + the authored birch crown a legitimate assembly?

**Short answer: no, not with any of these six. Yes, with a real birch trunk.**

The authored asset is not generic. From `E:\GNight\_staging\geo\gen_gap_props.py`:

```
:93   "Bark":     ((0.520, 0.505, 0.470), 1.00),   # birch: cream-white
:94   "BarkDark": ((0.075, 0.070, 0.065), 1.00),   # lenticels / branch scars
:544  # 1. SM_GapBirchClump -- multi-stem birch, the park's signature species
```

The crown is authored as **cream-white bark with near-black lenticels** — a deliberate, species-specific
choice, and birch bark is one of the most recognisable surfaces in a flashlight-lit park. That is exactly
the surface that cannot be faked, and it is the reason the brief's standard is right.

| candidate trunk | Verdict on assembly | Why |
|---|---|---|
| `10377361` pear | ❌ **actively wrong** | Pear bark is dark, deeply fissured and scaly. Against authored cream-white + black lenticels it reads as a different tree species at a glance, in silhouette-lit night. Also 76 MB — 30× the budget for the other trunks. |
| `10355649` rabbit sculpture | ❌ **disqualifying** | The "trunk" is sculpted, not botanical. Plus the author demands credit be given to **a second party, the sculptor** — a two-name attribution the ledger would have to carry. |
| `10235510` bark cut away | ❌ | Its defining feature is a section where the bark has been **removed**. A trunk whose bark is missing cannot carry a bark read. |
| `10230713` 1.41 m stump | ❌ **wrong form** | 1.41 m of stump + a 10 m ground patch. There is no trunk to join a crown to. |
| `10329532` 21.9 m whole tree | ❌ **wrong form** | It already has a canopy. Joining another crown to it gives two trees. And 559 k tris. |
| `10270293` unstated, 36 k tris | ⚠ **unverifiable** | Cheapest and the only "game ready" one, but species is unstated **and** the GLB carries no bounding box, so both the bark read and the scale are unknown until someone imports it. |

**None of the six is legitimate.** A wrong-species trunk is worse than no trunk, because it costs 129 MB of
budget and produces a tree that is visibly not a birch in the one shot where the player is closest to it.

---

## 3. Birch re-searched — third corpus, and the real answer

### 3.1 Zenodo `communities=3dbigdataspace` — the negative is real, and now controlled

| query | total | result |
|---|---:|---|
| `betula` | **0** | nothing |
| `береза` (`%D0%B1%D0%B5%D1%80%D0%B5%D0%B7%D0%B0`) | **0** | nothing |
| `берёза` (with yo) | **0** | nothing |
| `дерево` = "tree" (**CONTROL**) | **5** | ✅ control works — Cyrillic search reaches real content |
| `белый ствол` = "white trunk" | 1 | a jar, not a tree |
| `birch` | 12 | **byte-identical to the prior round's list** — Drinking horn, Pot, Salt Birch Bark Jar, Antique railroad lantern, 5× Finnish knives, dagger, 2× noise, 2× `by-nc-sa` gravestones |
| `birch tree` | 455 | OR-union noise; the 25 shown are Christmas/pine/palm/cherry/peepal/Christmas trees and headstones |

**The control test is the important part.** An earlier attempt returned a console-mangled `??????` and I could
not tell a real `0` from a mangled query. The `дерево` control returning **5** proves Zenodo's Cyrillic
search functions against this community, so the `береза` = 0 is a **genuine absence**, not an encoding failure.
This is the fourth consecutive round to measure `betula` = 0.

**Full Zenodo (no community filter, `type=dataset`) — the "birch" hits are science:**

```
q="birch"        TOTAL=12931   -> 4975996 "Moose browsing ... birch growth and insect herbivory"  [cc-zero]
                               -> 11005400 "birch pollen grains"                                [cc-by-4.0]
                               -> 7342949  "Trees out-forage understorey shrubs for nitrogen patches
                                            in a subarctic mountain birch forest"              [cc-zero]
                               -> 19884296 "Livox AVIA high frequency tree movement scans"      [cc-by-4.0]
q="birch tree photogrammetry" TOTAL=17439 -> 10233962 "198 yr Cupressus Sempervirens" (a CYPRESS)
```
Forest ecology, pollen, LIDAR movement. **Not one 3D birch model.**

### 3.2 Objaverse — the prior round's `0` was a 1-of-160 sampling error

The prior round searched **one** shard (`000-000`, 5,000 objects) and found 0 birch. I sampled **five more**
shards spread across the corpus:

```
shard 000-020 : gz=3627949 B  birch/betula string hits=0
shard 000-055 : gz=3630464 B  birch/betula string hits=1   ->  LOOKED like a hit
shard 000-090 : gz=3608437 B  birch/betula string hits=0
shard 000-125 : gz=3621230 B  birch/betula string hits=0
shard 000-159 : gz=2723309 B  birch/betula string hits=0
SAMPLED 25000 objects (+5000 from the prior round = 30000)
```

⚠ **I called shard 000-055 a hit and I was wrong.** Pulling the context shows the `birch` string is:

```
{"name": "birch", "slug": "birch", "uri": "https://api.sketchfab.com/v3/tags/birch"}   <-- a TAG
"description": "California sheep head (Semicossyphus pulcher) jaw from Birch Aquarium" <-- an AQUARIUM
```

A Sketchfab **tag** attached to some unrelated object, and **Birch Aquarium** in San Diego. **Zero birch
objects in 30,000 sampled.** So the prior round's negative is **corroborated on a 6× larger sample** — it was
right, and under-powered rather than wrong.

**The dataset cannot be searched server-side.** `datasets-server` is disabled for this repo:
```
GET /parquet -> {"error":"Not supported: dataset viewer is disabled in allenai/objaverse configuration."}
GET /search  -> HTTP 502 after 46 s
GET /filter  -> HTTP 502 "Unexpected error."  (SQL: "name" LIKE '%birch%')
```
The only account-free route is reading all **160** gzipped shards (576 MB). I did not do that; the 30,000-object
sample plus two full community searches is what I can defend.

### 3.3 **Sketchfab — and this is where the answer actually is**

Objaverse is a **frozen 2021 snapshot** of Sketchfab's CC content. The good birch scans were published
**after** it, which is precisely why two rounds of Zenodo+Objaverse searching returned nothing. Querying the
upstream source directly, `https://api.sketchfab.com/v3/search?type=models`:

**Five CC BY birch trunks, licence confirmed on the record, all `isDownloadable=True`:**

| Sketchfab UID | Title | Author | faces | verts | textures | Published | Note |
|---|---|---|---:|---:|---:|---|---|
| `a659ac2104dd42d69ca40e064496d382` | Birch trunk photogrametry | ondrasaur | 138,619 | 70,312 | 2 | 2022-05-02 | "my first photogrammetry model of a birch, that is slightly covered with **moss**". Tags: `tree,trunk,bark,nature,moss,roots,birch,photogrammetry,blender,scan,free` |
| `c3e05c384eda4efa823476751125c552` | **ABEDUL BLANCO (BETULA ALBA)** | rpasbierzo | 64,506 | 32,515 | 2 | 2020-04-05 | **"Modelo 3D de tronco de Abedul Blanco de los Ancares de Lugo."** `Betula alba` is a synonym of **`Betula pendula`** — the European white/silver birch. A **trunk**, correct species. |
| `d0fafdcb94fc4e4bba3cc1bf636080ff` | Birch trunk raw scan | frag112 | 119,229 | 59,712 | — | 2023-05-23 | "Another attempt to capture a tree trunk" — **title says birch, description does not confirm species.** |
| `88531669902949aca6062711cc6fca02` | Rotten birch log | Tomhaj | 17,502 | 8,976 | 2 | 2024-10-17 | 4k photogrammetry, **retopologised low-poly `.fbx` included**, tags include `unrealengine,lowpoly,free` |
| `a60836bb2fc24d65952c579fc2f2e82d` | Birch Trunk | dylanspicer | 10,000 | 5,330 | 2 | 2019-04-22 | Minimal desc, 10 k tris, tags `tree,bark,birch,photogram` |

Also found, both CC BY, both **not** trunks but worth noting: `e09d8d458271431397ace0fffd33dfb6`
"**Спил карельской березы. Karelian burch**" by DigitalLab of PetrSU (110,077 faces) — *Betula pendula var.
carelica*, i.e. the **Karelian birch of the Soviet north**, but a *спил* = a **sawn cross-section**, not a
standing trunk. And `20d9d6135e084b33bb4d02faf4dfe29e` "Burl of birch (Betula pendula)" (PetrSU, 179,999 faces) —
a burl, i.e. a knot.

### 3.4 ⚠ The best-matching model in existence is **unusable** — and this is the trap

`e8f076ff115349e5a5bfcecb7d921efd` — **"Swedish Birch Trunk - Scan / PBR / 8k"** by Edd (@Quadpatch).
This is by a wide margin the closest thing to what the project wants:

> "Photoscan of Swedish Birch tree. 16m poly model (16bit 16k textures) baked down to 67k polys, **8k PBR,
> properly UV'd textures**. Base color has been color-matched and "de-lit" to get closer to albedo.
> **Tree names: Betula pendula 'Dalecarlica' / Swedish Birch / European White Birch. Found in Göteborg, Sweden**"

Tags: `birch, betula, pendula, dalecarlica, european-white-birch, pbr, pbr-texturing, normal-map, albedo,
height-map, occlusionmap, metashape, sweden, ornas, 2022, noai`. 17,153 verts, 6 textures, `pbrType: specular`.

**And it must be rejected:**

```
isDownloadable = False
license        = {}          <-- EMPTY. No CC licence at all.
```

`isDownloadable=False` with an empty `license` object is why the search result had a blank licence. **This
model is view-only and carries no Creative Commons grant.** Recommending it would have put an unlicensed
asset at the centre of the birch gap. **Do not use it.**

Note also that its fields are `isDownloadable` / `isProtected` / `price` / `source` / `pbrType` — **not**
`downloadable` / `isFree`. My first probe used the wrong field names and got blanks; anyone re-checking this
should use the real ones.

### 3.5 The remaining blocker: Sketchfab downloads need an account

```
GET https://api.sketchfab.com/v3/models/c3e05c384eda4efa823476751125c552/download   -> HTTP 401
```

`isDownloadable=True` means **the author permits download**; the API still demands an OAuth token, which means
an account. **I was instructed not to create accounts, so I did not, and this is a genuine open blocker for
the main thread — not something I can close from here.**

**What the main thread can do, in order of preference:**

1. **Ask LO to authorise one free Sketchfab account.** That unlocks all five CC BY birch trunks, the cheapest
   and licence-cleanest path to closing the gap. Sketchfab registration is free and the assets are CC BY, so
   this creates no licensing exposure.
2. **Skip the trunk entirely and keep the authored birch.** `SM_GapBirchClump` already has correct bark colour
   and correct lenticels. At 28,912 tris it is not a hero asset, but it is *correct*, and in a dark rainy park
   lit by one flashlight, correct-and-plain beats wrong-and-detailed.
3. **Re-scan a birch trunk on location.** The park is Soviet-stylised; a birch is everywhere in reality. Costs
   time, produces a perfect species match, no licence at all.

**Do not** spend budget on the six Zenodo trunks. That is the one option that is both expensive and wrong.

### 3.6 Final birch verdict

> ## **CLOSED on existence and licence. BLOCKED on retrieval. The gap is real, small, and one account away.**

Stated precisely, so no future lane re-litigates it: **birch trees genuinely do not exist in Zenodo or
Objaverse** — `betula` = 0, `береза` = 0 with a working Cyrillic control, and 0 birch objects in 30,000
sampled Objaverse entries. That negative is now well-supported and should not be re-searched. **They do
exist on Sketchfab**, five of them CC BY, because Objaverse is a 2021 snapshot and the best birch scans
postdate it. **The prior rounds were not searching the wrong term — they were searching the wrong corpus.**

---

## 4. The 9 Objaverse records re-verified — 9/9 live, zero drift

Method: `HEAD` (with `-L`) on `https://zenodo.org/api/records/<id>/files/<key>/content`, strictly serial,
3 s apart, browser UA. Then a second serial pass over the record APIs for licence + creator.

| # | id | file | expected B | HEAD today | status |
|---|---|---|---:|---|---|
| 1 | `10302176` | `1888639ee3fb473199c081b0a00ce71f.glb` | 2,360,880 | 2,360,880 | ✅ byte-exact |
| 2 | `10344159` | `1676b1a731ca49749a2bb922d6c46538.glb` | 3,507,088 | 3,507,088 | ✅ byte-exact |
| 3 | `21569977` | `…_normalized_compressed.glb` | 921,248 | 921,248 | ✅ byte-exact |
| 4 | `21293001` | `04ef3c46e9484fec90d670c6555789d6.glb` | 16,812,876 | 16,812,876 | ✅ byte-exact |
| 5 | `10288902` | `8ea267e7a85d46249f0c2296328d3f69.glb` | 28,027,348 | 28,027,348 | ✅ byte-exact |
| 6 | `10383861` | `71d191aabc5e4b979ceee3c19526fd54.glb` | 33,357,444 | 33,357,444 | ✅ byte-exact |
| 7 | `10306298` | `cec1cb2f41b4471eadca216019a8f3e9.glb` | 12,502,100 | 12,502,100 | ✅ byte-exact |
| 8 | `21293097` | `c20840c198ca4b378362748ea2cd3a57.glb` | 3,679,988 | 3,679,988 | ✅ byte-exact |
| 9 | `10328169` | `fe516c430c3849fd995c9c8b89d587d1.glb` | 27,784,820 | 27,784,820 | ✅ byte-exact |

```
SUMMARY: ok=9  drift=0  fail=0
```

**Nothing moved. No licence changed. No creator changed. All 9 still `access_right=open`, `resource_type=Dataset`.**

Re-read licences and creators today, all matching the prior round exactly:

```
10288902  cc-by-4.0  kanistra
10302176  cc-by-4.0  KurtSteiner
10344159  cc-by-4.0  FelixMatveev
21293001  cc-zero    WirtualneMuzeaMalopolski
10306298  cc-by-4.0  uconn_library
21569977  cc-by-4.0  fitzwilliammuseum
21293097  cc-by-4.0  fitzwilliammuseum
10383861  cc-by-4.0  trolleway
10328169  cc-by-4.0  pervonharke
```

**Rate limit is real and still live.** Every HEAD returned a decrementing `x-ratelimit-remaining`:
`132, 131, 130, 129, 128, 127, 126, 125, 124`. The window is **133**. Budget ≤120 requests per window.

### 4.1 The `21569977` size question — resolved, and the prior round was right

The brief flagged `21569977` as suspect. It is **not** a moving target — it simply has **three** `.glb`
variants, which is why a naive "first non-compressed `.glb`" filter grabs the wrong one:

| file key | bytes |
|---|---:|
| `8ec564300b754d4a867e1319add9cd31.glb` (primary) | **4,748,268** |
| `8ec564300b754d4a867e1319add9cd31_normalized_optimized.glb` | 4,592,848 |
| `8ec564300b754d4a867e1319add9cd31_normalized_compressed.glb` | **921,248** |

I made this exact mistake in a first pass and got a wrong total; the corrected arithmetic reproduces the prior
round's figures **exactly**, which is the cross-check:

```
Tier 1 (compressed crest) = 2,360,880 + 3,507,088 + 921,248 + 16,812,876 + 28,027,348 + 33,357,444
                            = 84,986,884 B                                          <-- matches prior round
All 9                       = 84,986,884 + 12,502,100 + 3,679,988 + 27,784,820
                            = 128,953,792 B                                        <-- matches prior round
```

**`21569977` is stable at 4,748,268 B primary / 921,248 B compressed.** Round 4's "921,248" was a real
compressed derivative, correctly flagged by the prior round as a deliberate choice.

---

## 5. The 2K upgrade set — the gate is met, and it says **do not fetch**

The download agent correctly withheld these 67,803,728 B pending "a PIE screenshot showing 1K failing"
(`download_log.md` §9.1). **That evidence now exists** — `E:\GNight\_staging\shots\` holds **33** `park_*.png`
from today; the decisive run is the lettered A–K series (11 shots, 16:16:54→16:27:37) plus
`park_scale100.png` (17:49:05, the scale fix) — **12 shots** in the pass that applied the ground material.
I judged the two decisive frames with native vision, per the project's own gate rule (`AGENTS.md` §2.3).

### 5.1 `park_C_ground.png` (16:18) — the 1K ground under the flashlight cone

- ✅ **The material IS applied.** This is **no longer the UE checkerboard** — `AGENTS.md` §3.1's greybox-ground
  claim is obsolete for this frame. Real textured asphalt with a path, a kerb line, a painted line, decals.
- ✅ **1K is resolving.** Grain, aggregate and the paving/kerb edges all read cleanly at this camera distance.
  There is no texel mush, no bilinear blur, nothing that 2K would fix.
- ❌ **The real defect is colour.** The ground renders **lavender-pink**, not asphalt grey. That is the orange
  point light fighting a blue ambient in the grade, not a texture problem.
- ❌ **The real defect is UV scale.** Grain reads oversized — one 1K tile is stretched over too much ground, so
  the surface looks soft and plasticky at distance. Fixed by raising `Tiling`, which costs **0 bytes**.

### 5.2 `park_I_wall_macro.png` (16:24) — the arm's-length stress test

- ❌ **The wall has no material on it at all** — it renders flat magenta. You cannot evaluate 1K on a surface
  that carries no 1K texture. This shot was *supposed* to be the arm's-length material read and it isn't one.
- ❌ **The ground smears to a uniform blur at grazing angle.** That is the classic **anisotropic filtering /
  mip-bias** signature — the texture is being minified along the view direction. A material setting fix, 0 bytes.
- ❌ **Grade is broken globally** — the entire frame is magenta, two point lights float in a void with no
  attenuation structure, the wall is untextured.

### 5.3 Recommendation: **DO NOT FETCH THE 2K SET**

> **Not because disk is short — disk is irrelevant. 67,803,728 B is 0.15 % of the 43.83 GB free on E:.**
> Because **the evidence gate says the bottleneck is not resolution.**

What the 1K set cannot fix, in order of visual damage: the magenta grade, the untextured wall, the UV tiling,
the AF mip bias. What it *would* fix — a slightly crisper albedo at mid distance — is the *least* visible
problem in either frame.

**Correct next actions, in order, all free:**

1. Fix the grade/lighting so surfaces stop reading magenta.
2. **Apply a material to the wall** — there is literally nothing on it.
3. Raise `Tiling` on the ground so texel density matches the 10 m grid.
4. Set `r.MaterialQuality` high / raise anisotropic filtering to kill the grazing-angle smear.
5. **Re-shoot.** Only if a *materially applied* surface still reads soft at arm's length should the 2K set
   be fetched — and then fetch only `Asphalt033_2K-JPG.zip` (35,886,238 B) rather than all three.

I re-HEADed all three 2K URLs today. The redirect behaviour is confirmed live —
`https://ambientcg.com/get?file=<ID>_2K-JPG.zip` returns **exactly one 302** per file, to a tokenised CDN,
consistent with the 17 redirects in the 1K run. ⚠ **The byte counts are NOT re-verified today** (the CDN
returned no `content-length` to a `HEAD`); the figures below are carried from
`scan_download_verification_2026-09-27.md` §9 and are `UNVERIFIED as of this pass`.

| Priority | Asset | 2K-JPG URL | Bytes (from 27.09 08:57 doc) | 302 today |
|---|---|---|---:|---|
| 1 | `Asphalt033` | `./get?file=Asphalt033_2K-JPG.zip` | 35,886,238 | ✅ 1 |
| 2 | `PaintedPlaster017` | `./get?file=PaintedPlaster017_2K-JPG.zip` | 14,871,615 | ✅ 1 |
| 3 | `Bricks075A` | `./get?file=Bricks075A_2K-JPG.zip` | 17,045,875 | ✅ 1 |
| | **Total** | | **67,803,728** | |

---

## 6. THE FINAL CONSOLIDATED MANIFEST

One ordered, byte-counted, destination-mapped list. **Order = fetch order = import priority.**

### 6.1 Already on disk — do not re-fetch

| # | Family | Files | Bytes | Destination |
|---|---|---:|---:|---|
| — | ambientCG materials, 15 × 1K-JPG | 15 | 115,554,935 | `E:\GNight\_staging\downloads\ambientcg\materials\` |
| — | ambientCG HDRI, 2 × 1K | 2 | 7,122,450 | `…\ambientcg\hdri\` |
| — | Poly Haven models, 30 × glTF 1K | 171 | 86,141,142 | `…\polyhaven\models\<id>\` |
| — | Poly Haven HDRIs, 8 × 1K `.hdr` | 8 | 13,161,082 | `…\polyhaven\hdri\` |
| | **Subtotal — 196/196 PASS, delta 0 B** | **196** | **221,979,609** | |

### 6.2 To fetch — Tier 1, recommended now (6 files, 84,986,884 B)

Destination: `E:\GNight\_staging\downloads\objaverse\`

| Order | id | Destination filename | Bytes | md5 (integrity gate) | Why this order |
|---:|---|---|---:|---|---|
| 1 | `10302176` | `radiator_cc-by-4.0.glb` | 2,360,880 | `8a7442096f82c6c6315c4827da0c91b4` | Best value in the set: 2,090 tris, 1 mat, 3 textures, 2.4 MB. Soviet cast-iron. Cheapest way to prove the Zenodo→UE import path. |
| 2 | `10344159` | `soviet_sign_stp_cc-by-4.0.glb` | 3,507,088 | `87729bed1df1440f347bd58a1ccb36da` | 2,824 tris, 3 textures, "old sovied style circa 1930th", St Petersburg. Park signage + Soviet geography. |
| 3 | `21569977` | `ceiling_crest_cypriot_cc-by-4.0.glb` | 921,248 | `d331dd6e67e85ec80bafeabe2b65e8c7` | **Compressed LOD chosen deliberately** (not the 4,748,268 B primary). 138 k tris at 0.9 MB. |
| 4 | `21293001` | `info_board_cc0.glb` | 16,812,876 | `84e875acbdb072f94fcfc5a14d85d32a` | **The only CC0 in the set — zero attribution obligation.** 304 k tris, 3 textures. |
| 5 | `10288902` | `poplar_stp_cc-by-4.0.glb` | 28,027,348 | `a3e9af1d40a9f8d427b300be44cccc42` | 531 k tris, ~16 m tall, St Petersburg. Closes the Russian-geography tree gap. **Highest "eyeball it" risk** — tagged `#NatureAndCivChallenge` with an Instagram link, may be an art piece. |
| 6 | `10383861` | `kapotnya_soviet_hall_cc-by-4.0.glb` | 33,357,444 | `a89913c5dd4293a40e69f36189a9ed31` | The most valuable find: 843 k tris of real Soviet public-interior geometry. **Vertex-coloured, 0 image textures, ~60 m long — a base mesh / reference, NOT a shippable set piece.** |
| | | **Tier 1 total** | **84,986,884** | | |

### 6.3 To fetch — Tier 2, conditional (3 files, 43,966,908 B)

| Order | id | Destination filename | Bytes | md5 | Condition |
|---:|---|---|---:|---|---|
| 7 | `10306298` | `cheney_mills_spool_cc-by-4.0.glb` | 12,502,100 | `0394ab8f8349adc462d101f9bf80538a` | Only if the factory needs a large wooden spool. 300 k tris for a spool is very heavy. |
| 8 | `21293097` | `ceiling_crest_founders_cc-by-4.0.glb` | 3,679,988 | `f0971cfc062249f77e469a606d473d9b` | Only if #3 disappoints. Second variant of the same object family — largely redundant. |
| 9 | `10328169` | `bmp2_photogrammetry_cc-by-4.0.glb` | 27,784,820 | `8e3167f4b9bd87f4ceeadd61a8fdaf67` | **Reference only.** 488 k tris, **no rig, no animation**. Author's own words: "to be used as reference for 3D artists." Nothing in the GDD needs a Soviet IFV. |
| | | **Tier 2 total** | **43,966,908** | | |

### 6.4 Explicitly excluded

| Item | Bytes | Decision |
|---|---:|---|
| ambientCG 2K set (3 surfaces) | 67,803,728 | ❌ **Do not fetch.** §5.3. Gate met, gate says no. |
| `10377361` pear trunk | 76,257,156 | ❌ Wrong species (pear), 30× the budget. |
| `10270293` trunk (species unstated) | 2,444,152 | ❌ Unverifiable bark + no bounding box. |
| `10355649` rabbit sculpture | 8,601,912 | ❌ Not a tree; demands crediting a 2nd party. |
| `10329532` Boston whole tree | 21,570,104 | ❌ Has its own canopy; 559 k tris. |
| `10235510` bark-cut trunk | 10,294,028 | ❌ Bark deliberately removed. |
| `10230713` 1.41 m stump | 21,500,196 | ❌ No trunk height. |
| `e8f076ff…` Swedish Birch 8K | unknown | ❌ **`isDownloadable=False`, `license={}`. Unlicensed.** |
| 5 × CC BY Sketchfab birch trunks | unknown | ⏸ **Blocked — needs an account.** §3.5. |

### 6.5 Totals and free space

| Scenario | Fetch | Cumulative on disk | Free on E: after |
|---|---:|---:|---:|
| **Now (recommended)** | **84,986,884** | **306,966,493** | **46,980,531,196 B (43.75 GB)** |
| Tier 1 + Tier 2 | 128,953,792 | 350,933,401 | 46,936,584,688 B (43.71 GB) |
| Tier 1 + 2 + (if 2K were wrongly fetched) | 196,757,520 | 418,737,129 | 46,868,780,951 B (43.64 GB) |

```
Free space on E: right now  = 47,065,518,080 B  (43.83 GB)
Already downloaded         =    221,979,609 B
Recommended fetch (T1)     =     84,986,884 B
=> headroom after T1       = 46,980,531,196 B  (43.75 GB)  -- 99.8% of the drive still free
```

> **Disk space is not a constraint on any decision in this manifest.** Even the full 196,757,520 B of
> everything-including-the-rejected-2K-set costs 0.4 % of free space. **The binding constraints are
> justification and licence, not bytes.** That is the whole basis of the §5.3 recommendation.

### 6.6 Measured traps — carried forward, all still true

1. **Strictly serial.** One file at a time. ambientCG 1/1500 ms, Poly Haven 1/250 ms, **Zenodo 3 s**.
2. **ambientCG `get?file=` is a 302 to a tokenised CDN.** Re-confirmed today: exactly one 302 per 2K URL.
   **Follow redirects; never hardcode the CDN target.** Use `HttpClient` + `AllowAutoRedirect` + `ResponseHeadersRead`
   — `Invoke-WebRequest -OutFile` follows the redirect but returns **no response object**, which is exactly what
   destroyed the status column in an earlier run.
3. **Poly Haven `.gltf` is only a manifest.** The `.bin` may come from the **`4k` OR the `8k` folder** — never
   assume `8k`. Measured: **23 models from `8k`, 7 from `4k`, 0 from `1k`.** So "1K" assets carry 4k/8k
   *geometry*; do not budget them as 1k meshes.
4. **Zenodo rate-limits.** `x-ratelimit-limit: 133`, decrementing, with `retry-after`. Measured today
   132→124 across 9 HEADs. Budget ≤120/window; stop below 10 remaining.
5. **Browser `User-Agent` is mandatory** for Zenodo. Default curl gets 403. `scrapling` timed out entirely.
6. **Verify size AND md5 after every download.** The md5s above are from the record APIs — a real integrity gate.
7. **Transient `SEC_E_WRONG_PRINCIPAL` TLS errors occur** on Zenodo. Retry up to 3× with backoff.
8. **Never fetch the same path twice.** A file on disk at the exact expected size short-circuits; a
   *wrong-size* pre-existing file must be re-fetched and reported as STALE.
9. **8 Poly Haven model IDs now exist twice** — an FBX 2K in `_staging\ph\` and a glTF 1K in
   `…\downloads\polyhaven\models\`. Pick one per prop and delete the other.

---

## 7. README provenance block — copy-pasteable, verified as written

**Every URL in this block was HTTP-checked today. Two corrections to the existing draft are included, and
both matter.**

### 7.1 Licence pages, verified live

| Host / stack | Licence | URL | Checked |
|---|---|---|---|
| ambientCG | CC0 1.0 Universal | `https://creativecommons.org/publicdomain/zero/1.0/` | ✅ 200 |
| Poly Haven | CC0 1.0 Universal | `https://creativecommons.org/publicdomain/zero/1.0/` | ✅ 200 |
| Zenodo `3dbigdataspace` records | **CC BY 4.0** (per record) | `https://creativecommons.org/licenses/by/4.0/` | ✅ 200 |
| Zenodo record `21293001` | **CC0 1.0** | `https://creativecommons.org/publicdomain/zero/1.0/` | ✅ 200 |
| Sketchfab (birch, blocked) | **CC BY 4.0** | `https://creativecommons.org/licenses/by/4.0/` | ✅ 200 |
| HF `allenai/objaverse` **metadata dataset** | `odc-by` | ⚠ see 7.5 | ⚠ |

⚠ **`odc-by` is a different licence stack from CC BY and must not be conflated with it.** HF publishes
`cardData.license = odc-by` and `tags = […, license:odc-by, …]`, verified today. That governs **the metadata
dataset only**, not the 3D objects. Each object carries its own `license` field, and those are CC.
The canonical deed URL `https://opendatacommons.org/licenses/odc-by/1-0/` returns **404** today (as does
`…/odc-by/`); only `https://opendatacommons.org/` returns 200. **Cite the licence id, not the dead deed URL.**

### 7.2 ⚠ Two corrections to the current draft

1. **ambientCG per-asset URLs are `https://ambientcg.com/view?id=<ID>`, not `/a/<ID>`.**
   `https://ambientcg.com/a/Asphalt033` → 301 → `https://ambientcg.com/view?id=Asphalt033` (200). The old block's
   `/a/<ID>` pattern works only by redirect and should not be printed in a README.
2. **Poly Haven per-asset URLs are `https://polyhaven.com/a/<slug>`.** Verified 200 for
   `cobblestone_street_night`, `street_lamp_01`, `dead_tree_trunk`, `kloofendal_overcast`.

### 7.3 The block

```markdown
## Asset credits

### Licences

- **ambientCG** — CC0 1.0 Universal — https://creativecommons.org/publicdomain/zero/1.0/
  Host: https://ambientcg.com · per-asset: https://ambientcg.com/view?id=<ID>
- **Poly Haven** — CC0 1.0 Universal — https://creativecommons.org/publicdomain/zero/1.0/
  Host: https://polyhaven.com · per-asset: https://polyhaven.com/a/<slug>
- **Zenodo 3D scans (3dbigdataspace community)** — CC BY 4.0 per record —
  https://creativecommons.org/licenses/by/4.0/ · one record (21293001) is CC0 1.0
- **Sketchfab** — CC BY 4.0 per model — https://creativecommons.org/licenses/by/4.0/

### CC0 assets — attribution not required, credited as a courtesy

- **ambientCG** — 15 materials (1K-JPG) + 2 night HDRIs. CC0 1.0 Universal, no attribution required.
  Assets: Asphalt033, Asphalt031, PavingStones036, PavingStones046, PavingStones151, Gravel043,
  Ground109, CorrugatedSteel009, MetalWalkway014, Rust004, Bricks075A, Bricks097, Plaster007,
  PaintedPlaster017, Planks021, NightSkyHDRI001, NightEnvironmentHDRI001.
  Per-asset URL pattern: https://ambientcg.com/view?id=<ID>
- **Poly Haven** — 30 models (glTF 1K) + 8 HDRIs (1K .hdr). CC0 1.0 Universal, no attribution required;
  credited here at Poly Haven's request. Assets: concrete_road_barrier, concrete_road_barrier_02,
  street_lamp_01, street_lamp_02, painted_wooden_bench, modular_street_seating, modular_chainlink_fence,
  large_iron_gate, dead_tree_trunk, dry_branches_medium_01, dead_quiver_branch_01, planter_box_01,
  rollershutter_door, modular_airduct_rectangular_01, modular_airduct_circular_01,
  modular_industrial_pipes_01, old_military_crate, wooden_crate_01, steel_frame_shelves_01, barrel_03,
  wooden_ladder, portable_welding_cart, bench_vice_01, utility_box_01, caged_hanging_light,
  industrial_caged_sconce, pot_enamel_01, barrel_stove, pull_chain_light_socket, russian_food_cans_01,
  cobblestone_street_night, kloofendal_overcast, overcast_industrial_courtyard, industrial_workshop_foundry,
  dresden_station_night, roagland_overcast, roagland_clear_night, urban_alley_01.
  Per-asset URL pattern: https://polyhaven.com/a/<slug>
- **Zenodo 21293001 (CC0 1.0)** — "Information board of the Fablok steam locomotive" by
  WirtualneMuzeaMalopolski. Source: https://zenodo.org/records/21293001 (DOI: 10.5281/zenodo.21293001).
  Dedicated to the public domain under CC0 1.0 — https://creativecommons.org/publicdomain/zero/1.0/ .
  Attribution not required; credited as a courtesy.

### CC BY 4.0 assets — attribution REQUIRED

Each line carries Title, Author, source URL, licence URL, and a "Modified:" declaration, as CC BY 4.0
§3(a) requires. **Every "Modified:" line must be completed honestly before shipping** — if a mesh was
decimated, rescaled, retopologised or retextured, that is a modification and must be declared.

- "Mighty wounded tree" by kanistra. Source: https://zenodo.org/records/10288902
  (DOI: 10.5281/zenodo.10288902). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ .
  Modified: [decimated from 531,293 triangles to <N>; rescaled to <h> m; retextured — state what].
- "Radiator" by KurtSteiner. Source: https://zenodo.org/records/10302176
  (DOI: 10.5281/zenodo.10302176). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ .
  Modified: [state].
- "Stadium sign" by FelixMatveev. Source: https://zenodo.org/records/10344159
  (DOI: 10.5281/zenodo.10344159). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ .
  Modified: [state].
- "Ceiling Crest" by fitzwilliammuseum. Source: https://zenodo.org/records/21569977
  (DOI: 10.5281/zenodo.21569977). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ .
  Modified: [state — this is the normalized_compressed derivative, 921,248 B, not the 4,748,268 B primary].
- "Ceiling Crest" (Founder's Building) by fitzwilliammuseum. Source: https://zenodo.org/records/21293097
  (DOI: 10.5281/zenodo.21293097). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ .
  Modified: [state].
- "Cheney Mills Spool" by uconn_library. Source: https://zenodo.org/records/10306298
  (DOI: 10.5281/zenodo.10306298). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ .
  Modified: [state].
- "Forgoten soviet shop hall interior at Kapotnya" by trolleway. Source: https://zenodo.org/records/10383861
  (DOI: 10.5281/zenodo.10383861). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ .
  Modified: [state — this one WILL be modified; baked vertex colours, so it must be decimated and/or
  re-baked to a texture set before it goes near a shipping level].
- "BMP-2 photogrammetry 3D scan" by pervonharke. Source: https://zenodo.org/records/10328169
  (DOI: 10.5281/zenodo.10328169). Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ .
  Modified: [state].

### Birch — CC BY 4.0, PENDING ACCOUNT, NOT YET IN THE BUILD

Not yet downloaded (Sketchfab requires an account token). Listed so the provenance ledger is complete and
ready. Do not ship these lines until the assets are actually in the build.

- "Birch trunk photogrametry" by ondrasaur. Source: https://sketchfab.com/3d-models/a659ac2104dd42d69ca40e064496d382
  Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ . Modified: [state].
- "ABEDUL BLANCO (BETULA ALBA)" by rpasbierzo. Source: https://sketchfab.com/3d-models/c3e05c384eda4efa823476751125c552
  Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ . Modified: [state].
- "Rotten birch log" by Tomhaj. Source: https://sketchfab.com/3d-models/88531669902949aca6062711cc6fca02
  Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ . Modified: [state].
- "Birch trunk raw scan" by frag112. Source: https://sketchfab.com/3d-models/d0fafdcb94fc4e4bba3cc1bf636080ff
  Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ . Modified: [state].
- "Birch Trunk" by dylanspicer. Source: https://sketchfab.com/3d-models/a60836bb2fc24d65952c579fc2f2e82d
  Licensed CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ . Modified: [state].

### Not used, and must never be attributed as ours

- "Swedish Birch Trunk - Scan / PBR / 8k" by Edd (@Quadpatch) —
  https://sketchfab.com/models/e8f076ff115349e5a5bfcecb7d921efd — **NOT USED.**
  `isDownloadable=false` and the API returns an empty `license` object: it carries **no Creative Commons
  grant** and is view-only. It is the closest birch match that exists and it is **unlicensed**. Excluded on
  licence grounds.
```

### 7.4 Note on the Objaverse metadata dataset

Do **not** add an attribution line for `allenai/objaverse` as though it were a CC BY asset source. HF reports
`cardData.license = odc-by`, which is **Open Data Commons Attribution** governing the *metadata dataset*. If the
main thread wants a line for it, the honest form is:

```markdown
- **HuggingFace `allenai/objaverse` (metadata index only)** — Open Data Commons Attribution (`odc-by`),
  as published in the dataset card. This licence covers the **metadata index**, not the 3D objects it
  indexes; each object carries its own separate licence, listed above. See https://opendatacommons.org/ .
```

### 7.5 What is still UNVERIFIED in this block

- **No mesh was visually inspected.** Every one of the 9 Zenodo assets and all 5 birch candidates is
  unviewed. The `Modified:` lines cannot be completed until import.
- **Absolute scale is unresolved for 3 records** (`21569977`, `21293097`, `10344159`) and unusable for
  `10270293` — measure after import.
- **The 2K byte counts** in §5.3 are from the 27.09 08:57 doc; the CDN returned no `content-length` to a HEAD
  today. URL liveness was confirmed (1× 302 each).
- **Sketchfab-side licence divergence is unchecked.** All 9 Zenodo descriptions end "Source: Objaverse 1.0 /
  Sketchfab", so a Sketchfab-side divergence is possible. Zenodo's `access_right=open` + `cc-by-4.0` is the
  deposit of record and is what I verified.
- **The 5 birch records' byte sizes are unknown** — they cannot be obtained without a token.

---

## 8. What to close permanently

### 8.1 Puddle — **CONFIRMED STRUCTURAL. Close as WON'T-FIX. Never re-search.**

Re-measured this session:

```
Zenodo 3dbigdataspace  q="puddle"          TOTAL=0
Zenodo 3dbigdataspace  q="water surface scan" TOTAL=17079 -> "Clay water jug", "Christ of the Abyss",
                                                                     "Bomba Velha - Old Pump"
Zenodo 3dbigdataspace  q="rain puddle 3D"     TOTAL=15471 -> "Barricade", "Rain", "Tlaloc at The British Museum"
```

The `3dbigdataspace` puddle total is **0**, and the two looser queries return OR-union noise — a clay jug, a
statue, a barricade. Not water surfaces. Full-Zenodo `puddle` was 526 hits in the prior round, all biology
(*Copelatus* diving beetles, *Phrynobatrachus gutturosus* Guttural Puddle Frog, *Daphnia*, *Notonectidae*,
*Culicidae*), plus one airport-flooding **paper**. ambientCG has exactly one hit, `Ground050`, and it is a
**Material**, not a mesh.

**The structural reason is stronger than "nobody scanned one", and it does not depend on any search:**

> A puddle is **not a surface**. It is a Fresnel reflection of the sky and surroundings over a concave ground
> plane. It has no independent geometry to recover — its entire appearance is a function of the environment
> it happens to sit in. A scan would capture one puddle, at one moment, with one set of baked reflections that
> are **wrong the moment the sky or the flashlight moves** — and *a moving flashlight is this game's entire
> mechanic*. You cannot ship a static capture of a dynamic optical effect.

**This is a material job, not an asset job**, which is exactly what `MATERIAL_SPEC.md:827-829` already
concluded via the procedural-bake route. **Confirmed structural. Recommend it be closed permanently as
WON'T-FIX and that no future lane re-search it.**

### 8.2 Birch in Zenodo / Objaverse — **close that specific search, keep the Sketchfab one open**

- ❌ **Close:** "find a birch in Zenodo or Objaverse." Relaid four times with a working Cyrillic control,
  plus 30,000 sampled Objaverse objects. The negative is real and well-supported.
- ✅ **Keep open (one line, one decision):** "authorise one free Sketchfab account, or re-scan a birch."
  The assets exist, are CC BY, and are known by UID. That is a decision, not a research task.
- ❌ **Close:** the six Zenodo "trunk" records as birch candidates. Attribution is now resolved and **none of
  them is a birch**. Do not revisit.

### 8.3 Also worth closing

- **`by-nc` / `by-nc-sa` / `by-sa` in any future Objaverse search — excluded, permanently.** 11.1 % of the
  corpus. They are non-commercial and would do to 3D art exactly what the 44 XTTS-v2 lines do to the audio:
  **make the project unshippable.**
- **The 2K question is answered, not open.** Revisit only with a screenshot of a *materially applied* surface
  reading soft at arm's length.

---

## 9. Sources read this session

Every claim above traces to one of these. No inherited claim was accepted without an independent read.

| # | URL | What it proved |
|---|---|---|
| 1 | `https://zenodo.org/api/records/{10377361,10270293,10355649,10329532,10235510,10230713}` | All six: title, **creators** (the prior round's TODO), licence `cc-by-4.0`, file list + sizes + md5. `10377361` = **pear**, 76,257,156 B. `10355649` = **rabbit sculpture**, 2-party credit demand. `10235510` = bark **cut away**, Gulgong NSW. |
| 2 | Same, full body regexed for `faceCount\|vertexCount\|triangleCount\|polyCount` | **Zenodo exposes no geometry counts.** Field dumps quoted in §1. |
| 3 | Same, full body regexed for 12 species words | Only **one** species word in all six records: `pear`. |
| 4 | `…/files/<key>/content` with `Range: bytes=0-1048575` on 4 of the 6 | GLB JSON chunks → 36,215/138,619/263,307/568,757 tris; `10270293` bbox unusable (unit cube only); `10230713` is a 1.41 m stump. |
| 5 | `https://zenodo.org/api/records/{9 ids}` (2nd pass) | All 9: licence **and creator unchanged**, `access_right=open`. Discovered the third `.glb` variant on `21569977`. |
| 6 | `…/files/<key>/content` **HEAD** × 9, serial, 3 s apart | **9/9 HTTP 200, byte-exact, 0 drift.** `x-ratelimit-remaining` 132→124, limit 133. |
| 7 | `…?q=betula\|береза\|берёза\|birch\|birch tree&communities=3dbigdataspace` | 0 / 0 / 0 / 12 / 455. The 12 identical to the prior round. |
| 8 | `…?q=дерево&communities=3dbigdataspace` (**CONTROL**) | **5 hits** — proves Cyrillic search reaches content, so the `береза` zeros are real. |
| 9 | `…?q=белый ствол&communities=3dbigdataspace` | 1 hit — a jar. |
| 10 | `https://zenodo.org/api/records?q=birch&type=dataset` (no community) | 12,931 hits = forest ecology, pollen, LIDAR. **No birch 3D model.** |
| 11 | `https://huggingface.co/api/datasets/allenai/objaverse/tree/main/metadata` | 160 shards, `000-000` (3,621,001 B) … `000-159` (2,723,309 B). |
| 12 | `…/resolve/main/metadata/000-{020,055,090,125,159}.json.gz` | 25,000 objects sampled → **0 birch.** The 000-055 "birch" is a Sketchfab **tag** + "Birch Aquarium". |
| 13 | `https://datasets-server.huggingface.co/{parquet,search,filter}` | **Viewer disabled** for this repo; SQL filter 502s. No server-side search. |
| 14 | `https://api.sketchfab.com/v3/search?type=models&q=birch tree\|betula` | The upstream corpus **has** many birches. Source of the whole finding. |
| 15 | `https://api.sketchfab.com/v3/search?type=models&license=by&q=birch trunk` | 12 CC BY birch trunks by name. |
| 16 | `https://api.sketchfab.com/v3/models/{5 uids}` | Title, author, faces, verts, textures, `lic.slug=by`, `isDownloadable=True` for the 5 viable birch trunks. |
| 17 | `https://api.sketchfab.com/v3/models/e8f076ff115349e5a5bfcecb7d921efd` | **Betula pendula 'Dalecarlica'**, 8K PBR, Göteborg — **but `isDownloadable=False`, `license={}`. Unusable.** |
| 18 | `https://api.sketchfab.com/v3/models/<uid>/download` (anonymous) | **HTTP 401.** Sketchfab downloads need a token. |
| 19 | `https://api.sketchfab.com/v3/models/c3e05c384eda4efa823476751125c552` (field dump) | Real field names are `isDownloadable`/`isProtected`/`price`/`source`/`pbrType`, **not** `downloadable`/`isFree`. |
| 20 | `https://ambientcg.com/get?file={Asphalt033,PaintedPlaster017,Bricks075A}_2K-JPG.zip` **HEAD -L** | 1× 302 each — redirect behaviour confirmed live. Byte counts **not** returned to a HEAD. |
| 21 | `https://zenodo.org/api/records?q=puddle&communities=3dbigdataspace` | **TOTAL=0.** Puddle structural verdict re-confirmed. |
| 22 | `https://creativecommons.org/licenses/by/4.0/` · `…/publicdomain/zero/1.0/` | Both **200**. |
| 23 | `https://opendatacommons.org/licenses/odc-by/1-0/` and `/odc-by/` | **Both 404.** `https://opendatacommons.org/` = 200. Do not cite the dead deed URL. |
| 24 | `https://huggingface.co/api/datasets/allenai/objaverse` | `cardData.license=odc-by`, `tags=[…, license:odc-by, …]`. |
| 25 | `https://ambientcg.com/a/Asphalt033` | **301 → `/view?id=Asphalt033` (200).** The old `/a/<ID>` pattern is a redirect. |
| 26 | `https://polyhaven.com/a/{cobblestone_street_night,street_lamp_01,dead_tree_trunk,kloofendal_overcast}` | All **200**. `/a/<slug>` is the correct per-asset pattern. |

**Local files read (read-only):** `Research\objaverse_candidates_verified_2026-09-27.md`,
`_staging\build\download_log.md`, `_staging\geo\gen_gap_props.py` (grep), `Research\` listing,
`_staging\shots\park_C_ground.png`, `_staging\shots\park_I_wall_macro.png`, `Research\scan_download_verification_2026-09-27.md` (§9 grep).

---

*Written 2026-09-27. Local machine touched only to create this file; `$env:TEMP` scratch only (disposable).
No project file, no `Content\`, no `Config\`, no `Source\`, no Unreal Editor, no MCP:8000, no Blender, no
REAPER, no account, no login, no purchase, no asset-body download. Proxy `127.0.0.1:4444` confirmed down;
all traffic direct with a browser User-Agent. Zenodo requests issued this session: 6 record GETs + 4 GLB
range slices + 9 HEADs + 9 record GETs + 7 searches ≈ 35 of a 133-request window.*
