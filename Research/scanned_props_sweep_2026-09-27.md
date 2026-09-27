# Scanned Props & Structure Sweep — Night with Grandpa

**Date:** 2026-09-27 · **Lane:** web-research, broad sweep (second of two web lanes)

**Question:** for `L_ParkNight` (36 × 32 m, 1979 Soviet park) and `L_FactoryNight` (120 × 120 m, 9 m derelict factory), where do the *missing* prop/structure classes come from, under a hard bar of **zero purchases** and a licence that permits a **commercial** game?

**Result headline:** the gap is closable **entirely anonymously**, and the real bottleneck is *not* licensing — it is that **511 of Poly Haven's 521 CC0 models have never been downloaded** (the project has 30), and that **only 355 of ambientCG's 2 011 materials are actually photogrammetry** (17.6 %), so "prefer photogrammetry" is a per-asset filter, not a host property.

---

## 0. Method, scope, and the limits of this document

**Constraints honoured.** Read-only on disk. The only file written is this one. **No downloads of asset bodies. No account created. No purchase. Unreal Editor, MCP `:8000` and the build were never contacted.** All HTTP was `curl.exe` direct — **the local proxy `127.0.0.1:4444` was not used and not needed**; every request in this document went out direct.

**What "verified" means here.** Three levels, used consistently:

| Mark | Meaning |
|---|---|
| **VERIFIED** | I read the URL and the number came off it. Bytes from a live API, licences from the live API's own `license.slug` field, HTTP statuses from the actual response. |
| **SELF-REPORT** | The host's own page or the project's own existing doc says so, and I read the page, but I did not independently exercise the download. |
| **UNVERIFIED** | I could not get a trustworthy number this pass. Named explicitly in §8, never guessed. |

**One thing this document cannot give you, and it is not a small thing:** **byte sizes for every Sketchfab candidate.** Sketchfab's anonymous `/v3/models/<uid>` returns `archives: null`, and `/v3/models/<uid>/download` returns **`401`** (58 bytes). The archive byte count requires an authenticated token. So every Sketchfab row in §4 has a **face count and a vertex count but no bytes**, and that is marked, not filled in. Face count is the better proxy anyway: a 2 150 060-face photogrammetry scan and a 1302-face low-poly shell are not the same asset class, and `faceCount` alone tells you that.

**The API trap worth knowing before you read the tables:** ambientCG has **two API versions and the wrong one still answers `200`**. `api/v2/full_json?id=…&include=downloadData` returns a *reduced* record with **no `downloadData` key at all** — the `include` parameter is silently ignored, and you get `downloadFolders.default = {}` and no sizes. The working call is **`api/v3/assets?id=<ID>&include=id,title,technique,downloads`**, whose `downloads` is an **array** (PowerShell collapses it to a `PSCustomObject`, every property lookup then returns the `Length/Rank/Count` of the array itself — a very quiet failure). §6.0 has the exact working call.

---

## 1. Host capability table

This is the table main thread should decide from. **"Login needed" is about *downloading*, not searching.** Rate is what I observed, not a published limit.

| Host | What it actually has for us | Licence mix | Login to **search** | Login to **download** | Bulk / API route | Observed rate | Verdict |
|---|---|---|---|---|---|---|---|
| **Poly Haven** | **521 models + ~700 HDRIs.** Bench, bins, hydrant, gates, fences, pipes, ducts, roll-shutter, crates, barrels, ladders, tools, grass, moss, fern, shrubs, stumps, roots, leaf debris, **overhead crane**, **factory facade**, **apartment facade** | **100 % CC0** | No | **No** | `api.polyhaven.com/assets?t=models\|hdris`, `api.polyhaven.com/files/<id>` | 5.7 req/s, 0 errors, 0 × 429 | **PRIMARY. Use first.** Proven: 196/196 byte-exact already on disk |
| **ambientCG** | **2 011 materials + 429 HDRIs. NO 3D models at all** (`type=3DModel` is not a real filter — it returns the whole 2 894-row material library) | **100 % CC0** | No | **No** | `api/v3/assets?type=material&include=…` | ~0.9 req/s at 1 100 ms; earlier run 1/1 500 ms, 0 × 429 | **PRIMARY, materials + sky only.** Filter on `technique` |
| **Sketchfab** | The deepest scanned-prop library of anything reachable: photogrammetry of real London drinking fountains, cab shelters, air-raid shelters, mills, radiators, samovars, Soviet blocks | Mostly **CC BY 4.0**; some CC0; a large **CC BY-NC** / **CC BY-NC-SA** tail that is **REJECT** | **No** — `api.sketchfab.com/v3/search` fully anonymous, supports `license=`, `downloadable=`, `tags=`, `sort_by=-likeCount` | **YES — 401 without an account** | Full v3 search + `/v3/models/<uid>` + `/v3/models?user=<name>` | 0 × 429 with 300 ms delay across ~90 calls | **DISCOVERY ONLY.** Enormous value, zero anonymous bytes |
| **Smithsonian 3D** | Would be world-museum scanned objects | CC0 | — | — | — | — | **DOWN — site-wide outage, §3.1** |
| **Europeana** | Cultural-heritage *metadata* aggregator; its `type=3D` items are still `IMAGE`/`TEXT` previews on third-party hosts | Mixed; top hit **CC BY-NC 3.0** → REJECT | **No — the public key `apidemo` works** | n/a | `api.europeana.eu/record/v2/search.json?wskey=apidemo` | fast, no 429 | **No 3D geometry. Metadata only** |
| **DPLA** | US aggregator | Mixed | n/a | n/a | `api.dp.la/v2/items` | — | **Blocked: `{"error":"invalid_api_key"}` — §3.3** |
| **Library of Congress** | Photographs, prints, manuscripts | Rights-restricted | n/a | n/a | `loc.gov/search/?fo=json` | — | **Cloudflare-gated, 403 to any non-browser client — §3.4** |
| **Rijksmuseum** | Objects, no game-ready 3D | CC0 for some | n/a | n/a | `data.rijksmuseum.nl` | — | **400 without a key** |
| **Science Museum Group** | Object metadata | CC BY-SA 4.0 typically | No | n/a | web only; `?format=json` returns HTML | — | **No 3D downloads** |
| **V&A** | Object metadata — its 695 `"3d"` hits are **physical 3D-printed objects** | CC BY-NC mostly | **No — `api.vam.ac.uk/v2` is anonymous** | n/a | `api.vam.ac.uk/v2/objects/search` | fast | **No 3D geometry. Confirmed not a source** |
| **UK National Archives** | Documents | Mixed | No | n/a | `discovery.nationalarchives.gov.uk/API/search/v1` | fast | **No 3D** |
| **Wikimedia Commons** | 2D media only | Mixed | No | No | `w/api.php` | fast | **CONFIRMED EMPTY for 3D: 0 files — §3.5** |
| **Zenodo** | Academic photogrammetry **point clouds** | CC BY 4.0 dominant, some CC0, some **CC BY-NC-SA → REJECT** | No | No | `zenodo.org/api/records?q=…` | fast, no 429 | **Reject as prop source**: GB-scale archival point clouds, not game-ready meshes |
| **MyMiniFactory** | ~300 k scanned objects — huge in principle | **Per-object, designer-chosen. Not CC0** | No (JS app) | No | none usable | — | **REJECT — §3.6** |
| **BlenderKit** | 1 093 hits for "bench" alone; high-quality modelled props | `royalty_free` / own terms | **No — `blenderkit.com/api/v1/search` is anonymous** | **Yes (account/API key)** | `www.blenderkit.com/api/v1/search/?query=…` | fast | **Account-gated and not a clean CC licence. Skip** |
| **Poly Pizza / Kenney** | CC0, but **modelled low-poly**, not scanned | CC0 | No | No | web only | fast | **Wrong kind of asset** |
| **OpenHeritage3D** | Heritage building scans | Public | No | request-based | none | — | Not swept this pass — §8 |
| **Clemson 3D** | Historic-building laser scans | — | — | — | — | — | **HTTP 000**, connection failed — §8 |
| **Thingiverse / PrusaPrints** | Scans + prints | **Mostly CC BY-NC-SA → REJECT** | — | — | — | Thingiverse 403 Cloudflare | **REJECT on licence**, not access |
| **Objaverse** | ~800 k models | **Mixed incl. by-nc/by-nc-sa/by-sa, permanently excluded** | No | No | HF dataset | — | **9 records already verified live by the other lane — not re-litigated.** HF bulk paths I tried (`glbs.zip`, `object-paths.csv`) returned **404**; the working route is the `objaverse` loader, not raw resolve URLs |

### 1.1 The licence bar, applied

| Licence | Standing | Reason |
|---|---|---|
| **CC0 1.0** | ✅ **ACCEPT** | Poly Haven, ambientCG. Quote: *"You can copy, modify, distribute and perform the assets, even for commercial purposes, all without asking permission. You can include the raw files in your project, for example a video game."* — <https://docs.ambientcg.com/license/>. Poly Haven concurs: *"Our assets are all licensed as CC0, which is effectively Public Domain… You can use our assets for any purpose, including commercial work."* — <https://polyhaven.com/license> |
| **CC BY 4.0** | ✅ **ACCEPT (attribution owed)** | Sketchfab. Every UID in §4 was confirmed `license.slug = "by"`, `label = "CC Attribution"`, `isDownloadable = true` on the live `/v3/models/<uid>` call. A **credit-list obligation, not a blocker** — the same obligation the project's 5 CC BY birches already carry (`AGENTS.md` §4 item 12) |
| **Public domain** | ✅ ACCEPT | Where a host states it |
| **CC BY-NC (any)** | ⛔ **REJECT** | Non-commercial clause. Europeana's top `3d model` hit is `http://creativecommons.org/licenses/by-nc/3.0/`; Thingiverse's typical default is `by-nc-sa`; the one Zenodo `by-nc-sa-2.0` hit is a truck. Shipping any of these breaches the licence |
| **CC BY-NC-SA** | ⛔ **REJECT** | Non-commercial **plus** share-alike, which would propagate viral obligations onto the whole game |
| **CC BY-SA** | ⛔ **REJECT** | Share-alike would force derived game assets under the same terms. Excluded forever per the standing rule |
| **CC BY-ND** | ⛔ **REJECT** | No-derivatives blocks the normal art pipeline (Nanite, LODs, atlas merges, normal→displacement) |
| **MyMiniFactory per-object** | ⛔ **REJECT** | §3.6 — per-object, designer-chosen, and "Commercial Use: Not Allowed" exists and is enforced |
| **BlenderKit `royalty_free`** | ⛔ **REJECT** | Not a CC licence; download account-gated; the searchable field is not a licence grant |
| **Sketchfab Standard (editorial) Licence** | ⛔ **REJECT** | Sketchfab's own terms: editorial assets *"(a) cannot be used for any commercial or promotional use"* — <https://sketchfab.com/licenses>. All §4 rows are CC licences, not Standard — this is a trap to avoid, not a hit |

---

## 2. Per-class candidate tables

Legend: `SCAN` = photogrammetry/laser scan, `MODEL` = authored, **`ANON`** = downloadable anonymously, **`ACCT`** = needs a free account. Face count is the complexity signal.

### 2.1 PRIORITY A — Park structure

| Class | Best candidate | Host | Licence | Scan/Model | Faces | Bytes | Fetch | Fit note |
|---|---|---|---|---|---|---|---|---|
| **Park bench** | `painted_wooden_bench` | Poly Haven | CC0 | MODEL | — | **already on disk** 1 989 639 | **DONE** | Plus `modular_street_seating` (14 files, 7 617 972) |
| Park bench (scanned) | `Copenhagen street bench` | Sketchfab | CC BY | **SCAN** | 496 018 | UNVERIFIED | ACCT | Surfaced by `tags=photogrammetry` |
| **Park lamp post** | `street_lamp_01` / `street_lamp_02` | Poly Haven | CC0 | MODEL | — | **already on disk** 2 166 163 / 1 870 246 | **DONE** | ⭐ **This closes the "11 bare orbs" defect — the fixture is already on disk. The park's 11 lights need a `StaticMeshComponent`, not another download** |
| **Tree grate / tree guard** | `Grate002` | ambientCG | CC0 | **SCAN** | — | 5 234 045 | **ANON** | Flat grate as a material, not a fitted tree-well ring. Cheapest honest option |
| Tree grate (fitted) | `Tree Grate` `fc7d2a72160d43569c6338fa8aea48ee` | Sketchfab | CC BY | MODEL | 13 123 | UNVERIFIED | ACCT | Actual round tree grate, 6 487 verts |
| **Fence run** | `modular_chainlink_fence` | Poly Haven | CC0 | MODEL | — | **already on disk** 7 292 015 (8 files) | **DONE** | |
| Fence (damaged) | `Damaged Chainlink Fence` `2de20806f13e42179db627d263901ff4` | Sketchfab | CC BY | MODEL | 8 740 | UNVERIFIED | ACCT | Much better *story* than a clean fence |
| **Wrought-iron gate** | `large_iron_gate` | Poly Haven | CC0 | MODEL | — | **already on disk** 3 128 181 (5 files) | **DONE** | |
| Gate hardware | `gate_latch_01` | Poly Haven | CC0 | MODEL | — | **2 073 810** | **ANON** | 4 files. Closes the "gate is a flat plane" read |
| **Hedge** | `shrub_01`–`shrub_04` | Poly Haven | CC0 | MODEL | — | 6 874 632 / 1 958 342 / 1 621 497 / 1 904 632 | **ANON** | Four variants, instanced along a run. No scanned hedge exists anonymously |
| **Bus shelter** ⭐ | `Cab Shelter Russell Square` `64a1938a6d644af591df52fd6a25e3cc` | Sketchfab | CC BY | **SCAN** | 1 314 736 | UNVERIFIED | ACCT | **Best hit in Priority A.** Real London 1970s cab shelter, 657 154 verts |
| Bus shelter (low-poly) | `Abandoned Bus Shelter` `ccf5a5e803d041c4b8dde747cbfea088` | Sketchfab | CC BY | MODEL | 3 356 | UNVERIFIED | ACCT | Decay baked into the low poly |
| **Gazebo / pavilion** | `Victorian Gazebo / Pagoda` `884f710edaa243a0bc6d9fdf4f60aa8c` | Sketchfab | CC BY | MODEL | 641 597 | UNVERIFIED | ACCT | Iron-and-timber, reads as a park bandstand |
| Gazebo (set) | `European Buildings Asset Pack 3` `b4fe252345214a3ea1abc834af42944d` | Sketchfab | CC BY | MODEL | 15 677 | UNVERIFIED | ACCT | Whole façade set incl. pavilion |
| **Kiosk** | `korean_public_payphone_01` | Poly Haven | CC0 | MODEL | — | **5 573 641** | **ANON** | Not literally a kiosk, but a 1970s–80s Soviet-street steel booth — closest anonymous match |
| Kiosk (varied) | `Public Phone Booth` `d86b8632da384514965b9d920815334e` · `Ancient greek kiosk` `68f499bfdfe24b36ae9171a9eb0fe8d2` | Sketchfab | CC BY | MODEL | 4 758 / 42 978 | UNVERIFIED | ACCT | |
| **Monument / plinth** | `Bittaford Milestone` `1d6344ef197042b4a1b930a2b0e0758c` · `St Pancras Parish Marker` `13e44a0bcb33417bb74b38257cd5476e` | Sketchfab | CC BY | **SCAN** | 798 144 / 999 806 | UNVERIFIED | ACCT | Scanned standing stones. A granite plinth is what a 1979 Soviet park would have |
| Monument (classical) | `Lion Crushing a Serpent` `d5e6b6a11da646f68a5fcba661dcae99` · `Nile` `42e02439c61049d681c897441d40aaa1` | Sketchfab | CC BY | **SCAN** | 160 042 / 300 488 | UNVERIFIED | ACCT | `Rigsters`; 1 661 and 1 303 likes |
| **Statue** | `horse_statue_01` · `lion_head` · `concrete_cat_statue` | Poly Haven | CC0 | MODEL | — | §6.3 | **ANON** | `concrete_cat_statue` is the one that fits 1979 municipal-concrete park furniture |
| **Soviet park signage** | `Cattle Trough Woolwich Market 3` `15506b8a2d414130b8d5ec6ed08d71ca` · `Cattle Trough Clapham The Polygon` `48289cabb41a4e9db1c408e07393fd1f` | Sketchfab | CC BY | **SCAN** | 729 768 / 962 994 | UNVERIFIED | ACCT | Cast-stone street furniture — same fabric as Soviet notice plinths |
| Notice board | `standing_chalkboard_01` | Poly Haven | CC0 | MODEL | — | §6.3 | **ANON** | |
| **Drinking fountain** ⭐⭐ | `Drinking Fountain St James's Park` `00f52c7479d84886ae54f94d4161227d` · `Drinking Fountain Hyde Park` `fde10d1187e64983a70e94217e4f85ee` | Sketchfab | CC BY | **SCAN** | 785 720 / 1 646 514 | UNVERIFIED | ACCT | **Two independent scanned fountains, named for the two parks this project most resembles. No other host has this class at all** |
| Fountain (decayed) | `Defunct Paris Fountain #RealityScan` `18a6b832c70843e4ac3a240630393947` | Sketchfab | CC BY | **SCAN** | 1 000 004 | UNVERIFIED | ACCT | Explicitly `#RealityScan` — the horror read |
| Fountain (ornate) | `Burdett-Coutts Fountain` `b0ec2ec4e15143e3afe7b4a002bc6ecb` · `Drinking Fountain Barratt Gardens` `fadb7924554048fdb59dcaabf6714832` | Sketchfab | CC BY | **SCAN** | 1 672 300 / 1 998 848 | UNVERIFIED | ACCT | |
| **Litter bin** | `metal_trash_can` | Poly Haven | CC0 | MODEL | — | **4 979 502** | **ANON** | 7 files, includes a separate `rust` texture set — ideal for dereliction |
| Litter bin (scanned) | `Trash bin metal waste garbage can - free` `e915c0da07ce42a2b5ba080da135a751` | Sketchfab | CC BY | **SCAN** | 187 585 | UNVERIFIED | ACCT | Name says "free"; download is still account-gated |
| **Bollard** | `water_manhole_cover` · `power_box_01` | Poly Haven | CC0 | MODEL | — | 2 329 239 / 2 721 226 | **ANON** | No true bollard exists; these are the two closest street-furniture pieces |
| **Low wall / railing** | `Stairs & Railings` `a419edddce534968937313dcff8429e7` | Sketchfab | CC BY | **SCAN** | 987 363 | UNVERIFIED | ACCT | `ATD-London`, 588 874 verts. Cast-iron railing, the exact class |
| Railing + stair | `Ladder, Railing and Flood Light Set Up` `c75451c06c09431b908790bce04d329d` | Sketchfab | CC BY | MODEL | 10 744 | UNVERIFIED | ACCT | |
| **Air-raid shelter** ⭐ | `Salt Lane Air Raid Shelters` `ca6cda80412348bba5fad91fa3e5ad82` | Sketchfab | CC BY | **SCAN** | 374 347 | UNVERIFIED | ACCT | ⭐ **Unprompted find, and the best thematic match in the whole sweep.** A scanned brick WW2 shelter in a 1979 park is the most on-vision prop found, and it doubles as a factory-scale brick interior |

### 2.2 PRIORITY B — Park nature (ground class)

| Class | Best candidate | Host | Licence | Scan/Model | Bytes | Fetch | Fit note |
|---|---|---|---|---|---|---|---|
| **Grass** | `grass_bermuda_01` · `grass_medium_01` | Poly Haven | CC0 | MODEL (scanned source) | 1 417 618 / 3 037 989 | **ANON** | 4 files each. Two densities for a 36 × 32 m park |
| Grass (material) | `Grass001` | ambientCG | CC0 | **`surface-fully-procedural`** | 10 710 313 | ANON | ⚠ Honest caveat: **ambientCG's grass is procedural, not scanned.** Ground plane only |
| Grass (material alt) | `Grass005` | ambientCG | CC0 | `surface-procedural-bitmap-elements` | 10 442 657 | ANON | Slightly better element variation |
| **Moss** ⭐ | `Moss001` | ambientCG | CC0 | **`surface-photogrammetry`** | 11 020 175 | **ANON** | ✅ Real scan. The moss class is *fully* closable anonymously |
| Moss (mesh) | `moss_01` · `rock_moss_set_01` | Poly Haven | CC0 | MODEL | 902 622 / 1 927 078 | **ANON** | Moss as geometry, for rocks and kerbs |
| **Fern** | `fern_02` | Poly Haven | CC0 | MODEL | 1 139 462 | **ANON** | |
| Undergrowth | `nettle_plant` · `weed_plant_02` | Poly Haven | CC0 | MODEL | 2 467 115 / 2 039 331 | **ANON** | 1979 park beds want exactly this |
| **Reeds** | — | — | — | — | — | — | ⛔ **NOT AVAILABLE.** Sketchfab `license=by` + `reeds marsh` → **NONE**; ambientCG has no Reed asset. **Permanently impossible** — build from `grass_medium_01` |
| **Ivy on a wall** | `wall` `e384c79c2c7d477db3dbb45f7067b754` | Sketchfab | CC BY | MODEL | 290 696 | UNVERIFIED | ACCT | `Ivy pack (12 variations, lowpoly, LODs)` `0c80d67aa8fb4688bd1187518e4cc686` (234 likes) is the pragmatic pick |
| Ivy (material) | — | — | — | — | — | — | ⛔ ambientCG has **zero** Ivy materials across 2 011 assets |
| **Leaf litter** ⭐ | `ScatteredLeaves009` · `ScatteredLeaves008` | ambientCG | CC0 | **`surface-photogrammetry`** | 10 947 905 / 9 697 948 | **ANON** | ✅ Both scans. This class was previously invisible |
| Leaf litter (mesh) | `dry_quiver_leaf` · `bark_debris_01` | Poly Haven | CC0 | MODEL | 4 484 425 / 8 060 135 | **ANON** | Debris piles as geometry |
| **Dead branches** | `dead_quiver_branch_02` · `dead_quiver_trunk` · `dead_tree_trunk_02` | Poly Haven | CC0 | MODEL | 2 206 538 / 2 267 556 / 4 904 076 | **ANON** | 3 more, alongside the 3 already on disk |
| Dead twigs | `StickSet001` | ambientCG | CC0 | **`surface-photogrammetry`** | 3 759 119 | **ANON** | |
| **Stump** | `tree_stump_01` · `tree_stump_02` | Poly Haven | CC0 | MODEL | 3 936 881 / 4 466 538 | **ANON** | |
| Stump (scanned) | `Rotten snow covered tree stump` `9a55f228811441b3a618dd765aec2bab` | Sketchfab | CC BY | **SCAN** | 999 932 | UNVERIFIED | ACCT | `Colin.Greenall`, 499 957 verts, and it is *rotten* |
| Stump (scanned, 2) | `Old Poplar tree stump -free` `604a5c25e3b84fa0ae520460112c9f92` | Sketchfab | CC BY | **SCAN** | 78 646 | UNVERIFIED | ACCT | `matousekfoto`; named "-free", still account-gated |
| **Roots** | `root_cluster_01` · `root_cluster_02` · `single_root` | Poly Haven | CC0 | MODEL | 9 450 281 / 13 942 435 | **ANON** | Two clusters + a single for scattering |
| **Gravel** | `Gravel043` | ambientCG | CC0 | `surface-photogrammetry` | **already on disk** 10 405 844 | **DONE** | Plus a 14-strong scanned `Gravel030`–`Gravel043` family |
| Gravel (mesh) | `rock_07` · `boulder_01` | Poly Haven | CC0 | MODEL | 2 181 109 / 5 769 213 | **ANON** | |
| **Sand** | `sand_rocks_small_01` | Poly Haven | CC0 | MODEL | 23 808 396 | **ANON** | Largest single model in the batch — worth checking before pulling |
| **Soil / damp earth** ⭐ | `Ground111` · `Ground110` · `Ground108` | ambientCG | CC0 | **`surface-photogrammetry`** | 9 761 806 / 10 415 140 / 9 835 610 | **ANON** | `Ground` is a 90-strong scanned family. `Ground109` already on disk |
| **Mud** | `Ground111` (material) + `mud_road` (IBL) | ambientCG + Poly Haven | CC0 | SCAN | 9 761 806 / 1 581 783 | **ANON** | ⚠ ambientCG has **no `Mud` material at all** (0 hits). Damp earth = the scanned `Ground` family |
| **Standing water surface** | — | — | — | — | — | — | ⛔ **CONFIRMED IMPOSSIBLE, as predicted.** 0 ambientCG water surfaces; 0 water planes among Poly Haven's 521 models (only the `pond`/`stream` HDRIs). **A photo-scanned puddle bakes one frozen set of reflections** — the WON'T-FIX reasoning in `AGENTS.md` §4 item 14 stands. Flat plane + planar reflection |
| Path | `Pathway002` | ambientCG | CC0 | **`surface-photogrammetry`** | 5 383 897 | **ANON** | A scanned park path — connects the lamp and bench classes into a real route |
| Mulch | `WoodChips002` | ambientCG | CC0 | **`surface-photogrammetry`** | 5 943 056 | **ANON** | Under the tree grates |
| Path (scanned) | `Snow path` `d5c426d130524619b8553f99f20f9a74` · `Dusty path in the fields` `1386c844619e4006a916383158f7ade5` | Sketchfab | CC BY | **SCAN** | 1 000 104 / 447 772 | UNVERIFIED | ACCT | `Colin.Greenall` / `3dhdscan` |

### 2.3 PRIORITY C — Factory structure

| Class | Best candidate | Host | Licence | Scan/Model | Bytes | Fetch | Fit note |
|---|---|---|---|---|---|---|---|
| **Rusted steel plate** | `Rust004` | ambientCG | CC0 | `surface-fully-procedural` | **already on disk** 8 155 677 | **DONE** | ⚠ The existing log already flags it *"procedural, not a scan"* |
| Rusted plate (scanned) ⭐ | `Rails001` | ambientCG | CC0 | **`surface-photogrammetry`** | 8 707 061 | **ANON** | **The scanned-rust answer.** Full-height rusted steel with real weathering |
| **Riveted plate** | `MetalPlates001` / `MetalPlates008` | ambientCG | CC0 | `surface-fully-procedural` | 5 069 618 / 3 608 831 | ANON | ⚠ Procedural, but the rivet *pattern* is correct, which matters more than provenance on a 9 m wall |
| **Corrugated metal** | `CorrugatedSteel009` | ambientCG | CC0 | **`surface-photogrammetry`** | **already on disk** 3 912 365 | **DONE** | Already a scan; 11 more in the family |
| **Industrial pipe run** | `modular_industrial_pipes_01` | Poly Haven | CC0 | MODEL | **already on disk** 4 823 938 (8 files) | **DONE** | |
| Pipe run (2) | `modular_pipes` · `modular_pipes_plastic_01` | Poly Haven | CC0 | MODEL | 5 707 819 / 3 095 246 | **ANON** | Metal **and** PVC variants |
| **Ventilation duct** | `modular_airduct_circular_01` · `modular_airduct_rectangular_01` | Poly Haven | CC0 | MODEL | **already on disk** 1 991 846 / 2 766 753 | **DONE** | |
| **Roll shutter door** | `rollershutter_door` | Poly Haven | CC0 | MODEL | **already on disk** 2 342 983 (6 files) | **DONE** | |
| **Concrete floor, oil-stained** ⭐ | `Concrete047A` · `Concrete048` | ambientCG | CC0 | **`surface-photogrammetry`** | 8 614 118 / 7 536 748 | **ANON** | Scanned concrete. Oil staining applied on top, wear is real |
| Steel floor plate | `DiamondPlate009` | ambientCG | CC0 | **`surface-photogrammetry`** | 9 774 915 | **ANON** | Scanned, unlike the 8 procedural `DiamondPlate*` siblings |
| Grating | `Grate002` | ambientCG | CC0 | **`surface-photogrammetry`** | 5 234 045 | **ANON** | Doubles as catwalk grating and as a tree grate |
| **Wall panel** ⭐ | `modular_factory_facade` | Poly Haven | CC0 | MODEL | **17 253 513** | **ANON** | 16 files. Brick **and** doors **and** windows **and** a garage — one asset covers four Priority-C classes |
| Factory block | `LOW POLY - INDUSTRIAL WAREHOUSE` `316a80fb28c04e14933b8b1b40187c90` | Sketchfab | CC BY | MODEL | 140 faces | UNVERIFIED | ACCT | 140 faces, 96 verts — a whole building silhouette for nothing |
| **Oil drum** | `barrel_03` | Poly Haven | CC0 | MODEL | **already on disk** 574 136 | **DONE** | |
| Oil drum (varied) | `Barrel_01` · `Barrel_02` · `can_rusted` · `oil_tin` · `small_oil_can_01` · `metal_jerrycan` | Poly Haven | CC0 | MODEL | §6.3 | **ANON** | 6 more |
| Oil drum (scanned) | `Crushed rusty oil drum` `b1394e96fb1b4ebdb96a76524224358f` | Sketchfab | CC BY | **SCAN** | 187 672 | UNVERIFIED | ACCT | `juleswilcox`. Crushed **and** rusty |
| Oil drum (oily) | `Rusty and Oil Stained Oil Barrel` `c879b42696634752892c7f5e747c4ae4` | Sketchfab | CC BY | MODEL | 812 faces | UNVERIFIED | ACCT | Name is the fit; face count is tiny |
| **Cable spool** | `Cable Spool` `22ddb8e02f944fb7b5662f14fdc50e5e` · `Cable Reel` `0a519c279cf14335af4a71fa0245d79e` | Sketchfab | CC BY | MODEL | 1 664 / 48 144 faces | UNVERIFIED | ACCT | The `0a519c…` one is the usable one |
| **Machine bed** | `old_drill_press` · `drill_press_01` · `old_military_compressor` · `portable_generator` | Poly Haven | CC0 | MODEL | §6.3 | **ANON** | No class named "machine bed" exists; these four are the real substitutes |
| Machine shop ⭐ | `Old Sugar Factory in Early 20th Century Europe` `cf096a8047cb48ffa66e577d7738ea2a` | Sketchfab | CC BY | **SCAN** | 1 697 203 | UNVERIFIED | ACCT | 1.7 M faces of real industrial interior |
| Industrial shell | `Old Industrial Storage Building` `e1eb47d707ef4b559533b0c3df64bfd3` | Sketchfab | CC BY | **SCAN** | 2 750 173 | UNVERIFIED | ACCT | |
| **Roofing sheet** | `CorrugatedSteel001` | ambientCG | CC0 | `surface-fully-procedural` | 4 989 089 | ANON | |
| **Roof truss** | `Garage roof metal frame trusses and tiles` `4cc44fc1b4994744ba15094bb52047c4` | Sketchfab | CC BY | MODEL | 251 544 | UNVERIFIED | ACCT | ⭐ 9×12 m trusses — the right scale for a 9 m factory |
| Roof structure | `Timber Truss Roof Structure And Frame` `4cee9a687dc348e49851a40be6bac68a` | Sketchfab | CC BY | MODEL | 28 798 | UNVERIFIED | ACCT | |
| **Catwalk** | `KBE001 Utility Tunnel With Elevated Catwalk` `246a4c7ca47442d4a74761e1b2a19f7d` | Sketchfab | CC BY | MODEL | 2 150 060 | UNVERIFIED | ACCT | Elevated catwalk in a utility tunnel — exactly the factory's mezzanine idea |
| **Gantry / overhead crane** ⭐⭐ | `overhead_crane` | Poly Haven | CC0 | MODEL | **7 322 504** | **ANON** | **The single most valuable anonymous asset in this sweep.** 7 files, and it is the piece that makes a 9 m factory volume read as a factory |
| Gantry crane (scanned) | `Gantry Crane` `76119b46c26f436ba78f4b53c98fc935` | Sketchfab | CC BY | MODEL | 996 864 | UNVERIFIED | ACCT | |
| **Stair / ladder** | `wooden_ladder` | Poly Haven | CC0 | MODEL | **already on disk** 2 593 249 | **DONE** | |
| Stair (2) | `wooden_ladder_02` · `ladder_sectioned_01` · `modular_fire_escape` | Poly Haven | CC0 | MODEL | §6.3 | **ANON** | ⭐ `modular_fire_escape` (4 792 454 B) is also the **stair balustrade** class |
| **Wall lamp / caged sconce** | `industrial_caged_sconce` · `caged_hanging_light` | Poly Haven | CC0 | MODEL | **already on disk** 3 125 535 / 3 066 504 | **DONE** | |
| Lamp (more) | `hanging_industrial_lamp` · `industrial_wall_sconce` · `industrial_wall_lamp` · `industrial_pipe_lamp` · `mounted_fluorescent_lights` | Poly Haven | CC0 | MODEL | §6.3 | **ANON** | 5 more |
| **Chain** | `modular_electric_cables` | Poly Haven | CC0 | MODEL | 5 936 112 | **ANON** | Proxy. Sketchfab `Heavy chain` returns demons and morning stars — **no clean chain asset found on any host** |
| **Wooden pallet** | `wooden_crate_01` · `old_military_crate` | Poly Haven | CC0 | MODEL | **already on disk** 2 277 087 / 2 495 423 | **DONE** | Crates, not pallets |
| Pallet (scanned) | `Pile of Wooden Pallets [FREE]` `2ccafd822f494dbe89348eeca1908aa2` · `Wooden Pallets` `dba5c00928cd400796d9f6fffdd724b3` | Sketchfab | CC BY | 990 000 / 384 faces | UNVERIFIED | ACCT | `Abandoned Scans` / `YadroGames` |
| **Wall lamp** | `security_light` | Poly Haven | CC0 | MODEL | 2 383 856 | **ANON** | |
| **Factory window** | `rollershutter_window_01`–`03` · `large_castle_door` · `modular_factory_facade` | Poly Haven | CC0 | MODEL | §6.3 | **ANON** | No wired-glass or broken-window asset on any host. `OLD PAINTED WOODEN WINDOWS` `c60a6fe181e1482d96f9412a20c4a390` (738 faces) is the closest |
| **Rusted I-beam** | `Rails001` (material) + `modular_fire_escape` (mesh) | ambientCG + Poly Haven | CC0 | SCAN + MODEL | 8 707 061 / 4 792 454 | **ANON** | **No I-beam object exists on any host.** Compose it |
| **Brick wall** | `Bricks075A` · `Bricks097` | ambientCG | CC0 | **`surface-photogrammetry`** | **already on disk** 5 556 532 / 5 172 084 | **DONE** | Plus a **19-strong scanned `Bricks021`–`Bricks105` family** unclaimed |
| **Tiled wall** ⭐ | `Tiles098` | ambientCG | CC0 | **`surface-photogrammetry`** | 8 560 673 | **ANON** | Scanned. Plus 15 more scanned `Tiles*` |

### 2.4 PRIORITY D — Tower and home (cheapest place to buy right)

| Class | Best candidate | Host | Licence | Scan/Model | Bytes | Fetch | Fit note |
|---|---|---|---|---|---|---|---|
| **Soviet brick** | `Bricks0xx` family | ambientCG | CC0 | **SCAN** | ~5–6 MB each | **ANON** | Already have 2; `Bricks022`–`Bricks027` and `Bricks072`–`Bricks079` unclaimed |
| **Peeling plaster** | `PaintedPlaster017` · `Plaster007` | ambientCG | CC0 | **SCAN** | **already on disk** 4 721 132 / 8 071 422 | **DONE** | |
| Peeling wall (model) | `Abandoned Wall - Peeling Paint / PBR Game Asset` `efcacf3d37214fa6b7e242ba6816c2c4` | Sketchfab | CC BY | MODEL | 216 faces | UNVERIFIED | ACCT | Tiny but literally the class |
| **Old window frame** | `OLD PAINTED WOODEN WINDOWS` `c60a6fe181e1482d96f9412a20c4a390` | Sketchfab | CC BY | **SCAN** | 738 faces | UNVERIFIED | ACCT | `Colin.Greenall` |
| **Cast-iron radiator** ⭐ | `OXFORD` `cae9c196188245f0923aa298a9b1ab8c` · `BART` `b489f06859f440a7a6506c58e5b2e149` · `PLAIN 3K` `f100fab40964464a99103ffe53e6b8f5` · `KASZUB` `18456a0029a844a2a6c762daa38948da` | Sketchfab | CC BY | **SCAN** | 479 802 / 226 538 / 176 706 / 434 075 faces | UNVERIFIED | ACCT | ⭐ **Four independent scanned radiators from `termagroup`. No host has this class anonymously** |
| **Wooden floorboards** | `Planks021` | ambientCG | CC0 | **SCAN** | **already on disk** 7 052 612 | **DONE** | |
| Floorboards (more) | `Planks009` · `Planks022` · `Planks028` · `Planks029S/L` · `Planks032` · `Planks038` · `Planks039` · `Wood092` · `Wood033` | ambientCG | CC0 | **SCAN** | ~6–9 MB each | **ANON** | **11 unclaimed scanned plank assets** — the easiest class in the project to nail |
| **Linoleum** | — | — | — | — | — | — | ⛔ No `Lino`/`Linoleum` asset on any host. Sketchfab `by` + `linoleum floor` → **NONE**. `Carpet015` is a substitute, *not* linoleum, and claiming otherwise would be false |
| **Stove** | `barrel_stove` | Poly Haven | CC0 | MODEL | **already on disk** 2 146 911 | **DONE** | |
| Stove (2) | `electric_stove` · `scandinavian_masonry_heater` | Poly Haven | CC0 | MODEL | §6.3 | **ANON** | The two interiors `L_HomeDawn` needs |
| **Enamelware** | `pot_enamel_01` | Poly Haven | CC0 | MODEL | **already on disk** 1 744 727 | **DONE** | |
| **Samovar** ⭐ | `Samovar` `f428aa1644724b61895f1287b5a8db93` · `Russian samovar` `69dfc4a83b0742c6a7b53319a1cc8faa` | Sketchfab | CC BY | MODEL | 7 412 / 5 586 faces | UNVERIFIED | ACCT | ⭐ **Five separate samovars exist on Sketchfab CC BY — the most thematically specific class found, and the only host that has it** |
| **Curtains** | `Curtain Fabric with Organic Pattern` `0d672a10acf94737ba672b4f747f9c97` · `Cozy living room baked` `581238dc5fda4dc990571cdc02827783` | Sketchfab | CC BY | MODEL | 131 822 / 1 590 727 faces | UNVERIFIED | ACCT | |
| Curtains (material) | `Fabric045` | ambientCG | CC0 | **SCAN** | 9 237 703 | **ANON** | The *material*, not the drape |
| **Ceiling rose** ⭐ | `Saint Mary Major Ceiling` `77d1ca1418434c78b15f3b17a27cdb99` | Sketchfab | CC BY | **SCAN** | 805 523 | UNVERIFIED | ACCT | A real Victorian plaster ceiling rose — the only scanned one found |
| **Damp concrete** | `Concrete047A` / `Ground111` + `teufelsberg_inner` IBL | ambientCG + Poly Haven | CC0 | SCAN | §6.2/6.3 | **ANON** | |
| **Rusted water tank** | `Rusted Industrial Water Tank` `cfc37d0aff454f29a27c8ab3325f445b` | Sketchfab | CC BY | MODEL | 71 445 faces | UNVERIFIED | ACCT | |
| **Iron handrail** | `Stairs & Railings` `a419edddce534968937313dcff8429e7` | Sketchfab | CC BY | **SCAN** | 987 363 | UNVERIFIED | ACCT | |
| **Caged bulb** | `caged_hanging_light` · `industrial_caged_sconce` · `pull_chain_light_socket` | Poly Haven | CC0 | MODEL | **already on disk** | **DONE** | Plus `lightbulb_01` in §6.3 |
| **Stair balustrade** ⭐ | `modular_fire_escape` | Poly Haven | CC0 | MODEL | 4 792 454 | **ANON** | Cast-iron stair, anonymous, CC0 |
| Stair balustrade (scanned) | `Clemn_2019 10 11_3D balustrade` `da005d5a97524bda96789eb50097ed44` | Sketchfab | CC BY | **SCAN** | 1 386 976 | UNVERIFIED | ACCT | |
| **Soviet housing block** ⭐ | `modular_urban_apartments_facade` | Poly Haven | CC0 | MODEL | **16 217 894** | **ANON** | 13 files. The closest anonymous thing to a Soviet khrushchyovka |
| Soviet block (named) | `LOW POLY - SOVIET APARTMENT BUILDING 8K` `05229ac1d1f94e6c8cacaad91110c602` | Sketchfab | CC BY | MODEL | 10 392 faces | UNVERIFIED | ACCT | 1 085 likes. Low-poly, so a blockout only |
| **Tower interior** ⭐ | `Salt Tower Lower Room` `e70bf7f911984b4385e335ab294e028b` | Sketchfab | CC BY | **SCAN** | 967 469 | UNVERIFIED | ACCT | **A scanned tower *interior*, for a level that does not exist yet** |
| Tower blockout | `LOW POLY - ASIAN TOWER BLOCK` `694adf5094fa41f99a245ed822293f47` | Sketchfab | CC BY | MODEL | 3 148 faces | UNVERIFIED | ACCT | 3 148 faces for a whole tower silhouette |
| **Derelict factory (named)** | `LOW POLY - DERELICT FACTORY` `4e033f90eaaa4e68931af60f0309f537` | Sketchfab | CC BY | MODEL | 1 302 faces | UNVERIFIED | ACCT | Low-poly, so a collision/blockout proxy only |
| Rubble | `RUBBLE PILE - SCAN` `be4004fb62df4f6ab4869e1f7c339867` | Sketchfab | CC BY | **SCAN** | 176 202 | UNVERIFIED | ACCT | 88 347 verts of real debris |

### 2.5 PRIORITY E — Environment / IBL

Already on disk: `NightSkyHDRI001`, `NightEnvironmentHDRI001` (ambientCG) + `cobblestone_street_night`, `kloofendal_overcast`, `overcast_industrial_courtyard`, `industrial_workshop_foundry`, `dresden_station_night`, `rogland_overcast`, `rogland_clear_night`, `urban_alley_01` (Poly Haven). All ten are already night or overcast, so **Priority E is the best-covered class** — but it lacks the one specific thing: a night sky *with* a wet ground. Full byte/md5 table in §6.2. The five that matter most:

| Need | Asset | Bytes | md5 (1k) | Why |
|---|---|---|---|---|
| **Night IBL for the 11 bare orbs** ⭐ | `street_lamp_1k.hdr` | 1 779 341 | `ee2092411457ca1953b0937456d27f45` | `outdoor, urban, night, artificial light` — the correct IBL for a lamp-lit park |
| **Night sky with a disc** ⭐ | `satara_night_1k.hdr` | 1 873 456 | `da2e04a21cd271bd198d13cbc56ded4e` | `skies, night, clear, artificial light`. The existing `NightSkyHDRI001` is a bracketed panorama with no usable sky |
| **Night interior IBL** ⭐ | `small_empty_room_2_1k.hdr` | 1 477 109 | `6ef5a8c89ec36091cbc1547e5e5c96b7` | `indoor, urban, night, artificial light` |
| **Night interior IBL (2)** | `unfinished_office_night_1k.hdr` | 1 417 086 | `8bfa3cc1a920d71a40d8d2837d7bfbd0` | `artificial light, urban, night, indoor` |
| **Factory-interior IBL** ⭐ | `metro_noord_1k.hdr` | 1 745 415 | `341b0e5c1af242131ef9373137971e24` | A derelict metro station at night. For a 9 m factory interior this beats any "industrial" HDRI because it *is* a large enclosed derelict space |
| **Puresky industrial** | `industrial_sunset_02_puresky_1k.hdr` | 1 075 650 | `cd08a2898d4ad890e5f17d94214a6dd7` | Sky only, no ground — correct when the ground is your own 36 × 32 m plane. Smallest file in the set |

**Wet-asphalt IBL, honestly:** there is **no dedicated wet-asphalt IBL** on Poly Haven or ambientCG. The correct construction is an overcast or night sky plus a low-roughness asphalt material — `Asphalt031`/`Asphalt033` are already on disk and need roughness driven down at import. **A material parameter, zero bytes.**

---

## 3. The two hosts nobody has properly swept, plus the rest

### 3.1 Smithsonian 3D — **CURRENT STATE: SITE DOWN, and it is their own outage, not a WAF**

The prior run recorded `403 / "service interruption"`. Retested today, and the diagnosis can be sharpened, which matters because the two have different implications:

| Probe | Result | Reading |
|---|---|---|
| `https://3d.si.edu/robots.txt` | **`200`**, 2 135 B of real Drupal boilerplate | The **host is up**, serving static files normally |
| `https://3d.si.edu/` | **`403`**, 27 574 B, `T=0.448 s` | Not a slow timeout — an **instant, deliberate refusal** |
| `https://3d.si.edu/api/1.0/search?query=lamp&max=2` | **`403`**, 27 574 B | The **API** is refused too, same body |
| `https://3d.si.edu/models` | **`403`** | Every path |
| `http://3d.si.edu/` | `301` → https | Only the scheme redirect works |
| `https://www.si.edu/3d` | **`403`** | The main Smithsonian site also refuses this client |
| `https://api.si.edu/openaccess/api/v1.0/search?q=3D model&api_key=DEMO_KEY` | **`200`**, 11 032 B | **A different API on a different host works fine with the public `DEMO_KEY`** |

**The 403 body is the answer, and it is not a block page.** Verbatim from the response:

> `<title>Smithsonian site temporarily unavailable</title>`

That is Smithsonian's own maintenance/outage page. **Conclusion: `3d.si.edu` is in a service outage as of 2026-09-27, and `api.si.edu` (Open Access) is up.** Two consequences:

1. **Retrying is worth scheduling, but it is not urgent** — and it will not be fixed by a different User-Agent, path, or client. It needs them to bring the service back.
2. ⚠ **Do not route the "3D download" path through `api.si.edu`.** Open Access returns *metadata*, and its 3D-bearing records are things like *"Computed Tomography, Visualization, and 3D Modeling"* — a description of a process, not a mesh. The 3D binaries live on `3d.si.edu`, which is the host that is down. **Smithsonian is currently a zero-yield host, and no part of the §6 plan depends on it.**

### 3.2 Europeana — **it does work, anonymously, with a published demo key**

The prior run recorded "demanded an API key". Half-right. There *is* a working key and it is public:

```
GET https://api.europeana.eu/record/v2/search.json?wskey=apidemo&query=3D model&rows=3&profile=rich
→ HTTP 200, 9 868 B
```

`?wskey=apidemo` — the literal string `apidemo` — returns `200`. No registration, no email, no key request. So the "needs a key" claim is **RETRACTED**: the honest statement is *needs the literal string `apidemo`*, which any agent can read off the docs page.

**But it still cannot serve a single prop, and here is the evidence.** Three live results for `3D model`:

| Title | `rights` | Preview media type |
|---|---|---|
| `3D model` | `http://creativecommons.org/licenses/by-nc/3.0/` | `edmPreview` → `type=IMAGE` (a JPG on a Slovenian museum's WordPress) |
| `3D Model GP0253` | `http://creativecommons.org/publicdomain/zero/1.0/` | `edmPreview` → `type=3D` — but the URL is a **JPG on a private Swedish heritage site** |
| `3d-model, image 3d-modell, bild 3d-modell, bild` | `http://creativecommons.org/publicdomain/zero/1.0/` | `edmPreview` → **`type=TEXT`**, and it points at a **`.pdf`** |

Read that third column carefully, because it is the whole verdict: **Europeana is a metadata aggregator, not a geometry host.** Even the one record whose preview claims `type=3D` resolves to an image file on somebody else's server, and the third is a PDF. No mesh, no GLB, no OBJ, no PLY, no binary-download API. Worse, the top hit's licence is **CC BY-NC 3.0**, on the reject list. **Europeana yields zero usable assets and is dropped.**

### 3.3 DPLA — hard-blocked, and the error is unambiguous

```
GET https://api.dp.la/v2/items?q=bench   →  HTTP 403, 132 B
{"error":"invalid_api_key","message":"Invalid or inactive API key.",
 "documentation":"https://pro.dp.la/developers/responses#errors"}
```

Not a WAF, not a rate limit — **the API refuses to do anything without a registered key**, and `pro.dp.la` is the paid tier. **Zero yield. Dropped.**

### 3.4 Library of Congress — Cloudflare-gated; the 403 is a real challenge

```
GET https://www.loc.gov/search/?q=3d&fo=json&c=2   →  HTTP 403, 5 800 B
```

The body is not an error page, it is a Cloudflare interstitial. Verbatim:

> `Just a moment...` … `Enable JavaScript and cookies to continue (function(){window._cf_chl_opt = …`

With `Accept: application/json` and a full browser header set, still 403. `https://www.loc.gov/item/music/` → 403 as well. **`tile.loc.gov` resolves** (404 on my synthetic path, so DNS + TLS are fine) — only the edge is gated.

**Assessment:** a real browser could read LoC, so the block is not permanent — but **LoC would not help even if it opened.** LoC's digitised content is photographs, prints and manuscripts; its 3D-ish holdings are *physical* 3D-printed objects and *stereographs*; and its photographs are rights-restricted rather than CC. There is no CC0 scanned-prop class here. **Not worth a browser session. Dropped.**

### 3.5 The rest, honestly

| Host | What I actually got | Verdict |
|---|---|---|
| **Wikimedia Commons** | `list=allimages&aimime=…` for `model/gltf-binary`, `model/vrml`, `application/obj` → **`count=0` for every one.** And `srsearch=filetype:glb` in namespace 6 → `totalhits: 0` | ⭐ **Definitively settled: Commons has no 3D-model library. Do not re-check.** A prior belief that Commons 3D exists is **wrong** |
| **Rijksmuseum** | `data.rijksmuseum.nl/search/collection?q=3d` → **HTTP 400** | Needs a registered key. Zero yield |
| **Science Museum Group** | `collection.sciencemuseumgroup.org.uk/search/objects?q=3d&format=json` → **HTTP 200 but returns HTML**, not JSON | No usable API, no 3D binaries |
| **V&A** | `api.vam.ac.uk/v2/objects/search?q=3d&page_size=2` → **HTTP 200, anonymous, 695 records.** Inspecting them: `O1458236 → 3D Print`, `O1457334 → 3D print` | ⭐ **Anonymous API confirmed working — and definitively the wrong thing.** All 695 hits are *physical objects that are 3D prints*. No digital 3D assets |
| **UK National Archives** | `discovery.nationalarchives.gov.uk/API/search/v1/records?sps.searchQuery=3d` → **HTTP 200** | Documents. No 3D |
| **Zenodo** | `zenodo.org/api/records?q=…` → **HTTP 200, anonymous, licence machine-readable.** But: `Point-Cloud (3D Scan)`, `Conegliano Italian Synagogue - Point Cloud`, `BMP-2 photogrammetry 3D scan`, and `Day 048: 7th Gen Ford Thunderbird` (licence **`cc-by-nc-sa-2.0`** → reject) | ⭐ **Accessible, correctly licensed, and useless here.** An *archival* corpus: research point clouds of tanks, tombs and synagogues, 100 M+ vertices, no PBR textures, no LODs, no game-ready topology. **Reject as a prop source** — but it is the right host if the project ever wants a *reference* scan of a real industrial interior |
| **MyMiniFactory** | `search?q=park+bench` → **HTTP 200, 265 508 B**, but a JS app: `0` occurrences of `cc0` and `0` of `/object/` in the served HTML. The licence-filter URL **302-redirects** | ⛔ **REJECT — §3.6** |
| **Clemson 3D** | `digital.library.clemson.edu/digital/collection/3d` → **HTTP 000**, connection failed | Unreachable from here. §8 |
| **OpenHeritage3D** | `openheritage3d.org` → 200 | Not swept. §8 |

### 3.6 MyMiniFactory — why it is rejected even though it is the biggest scanned library found

This deserves explicit reasoning, because on volume alone it would win: roughly 300 000 scanned objects, and `q=park bench` really does return `200` with a quarter-megabyte of payload. It fails on **licence architecture**, and the licence page says so in plain words. Verbatim from `https://www.myminifactory.com/pages/object-licensing`:

> *"**Remixing — Allowed / Not Allowed.** Some designers are happy for you to remix and share their work, some are not. Please check the license the designer has selected for their design on the object page."*
>
> *"**Commercial Use — Allowed / Not Allowed.** You might be able to use objects for your own commercial purposes — other designers strictly forbid this. The intentions of the designer will vary and can be seen on the individual object pages."*
>
> *"When using objects commercially, please make sure to continue to mention the designer, including linking back to the object page on MyMiniFactory."*

So: **the licence is per-object and designer-chosen, there is no site-wide CC grant, and the "Commercial Use: Not Allowed" case exists and is respected by the platform.** Against a bar that is *absolute* and must hold for every shipped byte, that is disqualifying — each object would need individual hand-verification, on a JS page that serves its licence metadata to no anonymous client. The search filter that looks like it does this (`minifilters[license][]=cc0`) **302-redirects and yields nothing**, and the string `cc0` appears **zero** times in the served HTML. **Rejected.**

---

## 4. Sketchfab as an anonymous discovery engine

**Mechanics, all VERIFIED this pass.** The search API needs no key:

```
https://api.sketchfab.com/v3/search?type=models&q=<q>&downloadable=true&license=by&count=5&sort_by=-likeCount
```

- `license=` accepts `cc0`, `by`, `by-nc`, … and **works as a real filter**. Probed: `by` → 200/2 results for `bench`; `cc0` → 200/1; `by-nc` → 200/1; `cc0,by` → **400**; `public-domain` → **400** (not a valid slug).
- `tags=photogrammetry` works and is the single most valuable filter: `q=bench&tags=photogrammetry&license=by` returns 3 results where the unfiltered query returns Sonic the Hedgehog.
- ⚠ **Gotcha that will bite the next agent:** the search response's `license` object has an **empty `slug`** (`slug='' label='CC Attribution'`). **The `slug` is only populated on `/v3/models/<uid>`.** Anything that reads the slug from search results gets `''` and will conclude "no licence". Always confirm on the model endpoint.
- `sort_by=-likeCount` is the relevance fix. Default relevance is bad enough that `q=hedge` returns *Sonic the Hedgehog* and `q=bollard` returns *traffic cones*.
- `?user=<name>` lists an uploader's whole catalogue — the highest-yield discovery route in this sweep (§4.2).
- **`/v3/models/<uid>/download` → `401`, 58 B.** Confirmed on `2ee2bc87756d4bf0932d83ab860ddb8f`.

### 4.1 The top-12 missing classes — best CC0 / CC BY match each

**Every row was individually re-confirmed** by calling `/v3/models/<uid>` and reading `license.slug`, `isDownloadable`, `faceCount`, `vertexCount`. **57 of 57 real UIDs returned `lic=by` / `'CC Attribution'` / `dl=True`.** Bytes UNVERIFIED for the reason in §0. **All rows require a free account to download.**

| # | Class | Name | uid | Licence | Faces | Verts | Type | Uploader |
|---|---|---|---|---|---|---|---|---|
| 1 | **Park lamp post** (alt) | `Powe Poles` | `cbc37f2a61a9416eaa33aad157507670` | **CC BY** | 3 758 | — | model | Gunnar Correa |
| 2 | **Tree grate** | `Tree Grate` | `fc7d2a72160d43569c6338fa8aea48ee` | **CC BY** | 13 123 | 6 487 | model | nathanielmoore |
| 3 | **Hedge** | ⛔ nothing usable — nearest is `Wall Plant (Phytowall)` `e0fa69d5ce344b37be4f10ca2646b301` | — | CC BY | 4 518 | — | model | MAR.COS. |
| 4 | **Gazebo** | `Victorian Gazebo / Pagoda` | `884f710edaa243a0bc6d9fdf4f60aa8c` | **CC BY** | 641 597 | 349 108 | model | lpfeffer |
| 5 | **Bus shelter** ⭐ | `Cab Shelter Russell Square` | `64a1938a6d644af591df52fd6a25e3cc` | **CC BY** | 1 314 736 | 657 154 | **SCAN** | artfletch |
| 6 | **Kiosk** | `Public Phone Booth` | `d86b8632da384514965b9d920815334e` | **CC BY** | 4 758 | — | model | tribhuvantechnoart |
| 7 | **Monument** ⭐ | `Bittaford Milestone` | `1d6344ef197042b4a1b930a2b0e0758c` | **CC BY** | 798 144 | 398 727 | **SCAN** | artfletch |
| 8 | **Statue** | `Lion Crushing a Serpent` | `d5e6b6a11da646f68a5fcba661dcae99` | **CC BY** | 160 042 | — | **SCAN** | Rigsters |
| 9 | **Soviet park signage** | `St Pancras Parish Marker` | `13e44a0bcb33417bb74b38257cd5476e` | **CC BY** | 999 806 | 499 905 | **SCAN** | artfletch |
| 10 | **Drinking fountain** ⭐⭐ | `Drinking Fountain St James's Park` | `00f52c7479d84886ae54f94d4161227d` | **CC BY** | 785 720 | 392 862 | **SCAN** | artfletch |
| 10b | **Drinking fountain** ⭐ | `Drinking Fountain Hyde Park` | `fde10d1187e64983a70e94217e4f85ee` | **CC BY** | 1 646 514 | 823 257 | **SCAN** | artfletch |
| 11 | **Litter bin** | `Trash bin metal waste garbage can - free` | `e915c0da07ce42a2b5ba080da135a751` | **CC BY** | 187 585 | 93 745 | **SCAN** | matousekfoto |
| 12 | **Wrought-iron railing** | `Stairs & Railings` | `a419edddce534968937313dcff8429e7` | **CC BY** | 987 363 | 588 874 | **SCAN** | ATD-London |

**Hedge is the one class where Sketchfab has nothing usable** — every `license=by` hit for "hedge" is *Sonic the Hedgehog*. Close it anonymously from Poly Haven `shrub_01`–`04`.

### 4.2 The four uploaders that actually matter — `?user=` is the real discovery engine

Walking four catalogues by hand is how this sweep found almost everything photogrammetric, and it is cheap: one request each.

| Uploader | Catalogue | Why they matter |
|---|---|---|
| **`artfletch`** | 24+ London heritage scans, 0.5–2 M faces each, all CC BY | ⭐ **The single best photogrammetry source for this project.** Two scanned drinking fountains, a scanned cab shelter, scanned air-raid shelters, a **scanned salt tower interior**, a scanned Victorian ceiling rose, parish markers, milestones, cattle troughs, a Roman wall |
| **`Colin.Greenall`** | 23 models, all CC BY, all downloadable | ⭐ **`LOW POLY - DERELICT FACTORY`, `LOW POLY - SOVIET APARTMENT BUILDING 8K`, `LOW POLY - ASIAN TOWER BLOCK`, `RUBBLE PILE - SCAN`, `Rotten snow covered tree stump` (999 932 faces), `Snow path` (1 000 104), `OLD PAINTED WOODEN WINDOWS`.** Soviet + derelict + raw scans, one account |
| **`termagroup`** | Museum-grade object scans | ⭐ **Four cast-iron radiators**, 176 k–479 k faces each. A radiator exists on **no other reachable host** |
| **`matousekfoto`** | Free public scans | Stump (78 k), forest mud puddle (318 k), a litter bin (187 k). Consistently named *"-free"*, still account-gated |

Also worth one request each: **`Abandoned Scans`** (990 000-face pallet pile, 50 000-face brick building), **`3Dystopia`** (two photogrammetric building scans), **`grzes19`** (1 697 203-face 20th-century sugar factory), **`hellotaia` / `Sergey Shavin`** (samovars).

### 4.3 The account decision, stated plainly

Sketchfab is where the *scanned* prop classes live — drinking fountains, cab shelters, radiators, samovars, a salt tower interior, an air-raid shelter, a 1.7 M-face sugar factory. **None exist on any anonymous host.** Download needs one free account, and the licence is CC BY, so the cost is a credit line, not money. That is a **one-account, zero-spend decision for the LO** — and until it is made, the ceiling on scanned detail is the CC0-only anonymous set in §6.

---

## 5. Consolidated gap table

**86 classes** across Priorities A–E. Verdicts:

- **COVERED-ALREADY** — an on-disk asset already serves it. **Re-downloading is waste.**
- **CLOSABLE-ANON** — a CC0 asset exists on Poly Haven or ambientCG, fetchable with no account. **Free to close today.**
- **NEEDS-ACCOUNT** — only a CC BY Sketchfab scan exists, so a free account is required. Not a purchase.
- **IMPOSSIBLE** — no asset on any host. Must be built, composed, or parameterised.

| Priority | Class | Verdict | Closest asset |
|---|---|---|---|
| A | Park bench | **COVERED-ALREADY** | `painted_wooden_bench`, `modular_street_seating` |
| A | **Park lamp post** | **COVERED-ALREADY** | ⭐ `street_lamp_01` + `_02`. **The bare-orbs defect is an import problem, not a sourcing problem** |
| A | Tree grate | CLOSABLE-ANON | `Grate002` (scan) |
| A | Park fence run | **COVERED-ALREADY** | `modular_chainlink_fence` |
| A | Hedge | CLOSABLE-ANON | `shrub_01`–`04` |
| A | Gazebo / pavilion | **NEEDS-ACCOUNT** | `884f710edaa243a0bc6d9fdf4f60aa8c` |
| A | Bus shelter | **NEEDS-ACCOUNT** | `64a1938a6d644af591df52fd6a25e3cc` (SCAN) |
| A | Kiosk | CLOSABLE-ANON | `korean_public_payphone_01` |
| A | Monument / plinth | **NEEDS-ACCOUNT** | `1d6344ef197042b4a1b930a2b0e0758c` (SCAN) |
| A | Statue | CLOSABLE-ANON | `horse_statue_01`, `lion_head`, `concrete_cat_statue` |
| A | Soviet park signage | **NEEDS-ACCOUNT** | `13e44a0bcb33417bb74b38257cd5476e` (SCAN) |
| A | Drinking fountain | **NEEDS-ACCOUNT** ⭐ | `00f52c7479d84886ae54f94d4161227d` (SCAN) — **no anonymous source exists** |
| A | Litter bin | CLOSABLE-ANON | `metal_trash_can` |
| A | Bench variants | CLOSABLE-ANON | `outdoor_table_chair_set_01`, `folding_wooden_stool`, `wooden_picnic_table` |
| A | Tree grate (fitted) | **NEEDS-ACCOUNT** | `fc7d2a72160d43569c6338fa8aea48ee` |
| A | Bollard | CLOSABLE-ANON | `water_manhole_cover`, `power_box_01` |
| A | Low wall / railing | **NEEDS-ACCOUNT** | `a419edddce534968937313dcff8429e7` (SCAN) |
| A | Wrought-iron gate | **COVERED-ALREADY** | `large_iron_gate` + `gate_latch_01` (new) |
| A | **Air-raid shelter** | **NEEDS-ACCOUNT** ⭐ | `ca6cda80412348bba5fad91fa3e5ad82` (SCAN) — unprompted find |
| B | Grass | CLOSABLE-ANON | `grass_bermuda_01`, `grass_medium_01` |
| B | Fern | CLOSABLE-ANON | `fern_02` |
| B | **Reeds** | **IMPOSSIBLE** | Zero hits on Sketchfab `by`; no ambientCG Reed. Build from `grass_medium_01` |
| B | Moss | **CLOSABLE-ANON (scanned)** ⭐ | `Moss001` is `surface-photogrammetry` |
| B | **Ivy on a wall** | **NEEDS-ACCOUNT** | `e384c79c2c7d477db3dbb45f7067b754`. ambientCG: **0** Ivy materials |
| B | Leaf litter | **CLOSABLE-ANON (scanned)** ⭐ | `ScatteredLeaves009` / `008`, both photogrammetry |
| B | Dead branches | CLOSABLE-ANON | 3 more `dead_*` + `StickSet001` (scan) |
| B | Stump | CLOSABLE-ANON | `tree_stump_01/02`; scanned `9a55f228811441b3a618dd765aec2bab` needs account |
| B | Roots | CLOSABLE-ANON | `root_cluster_01/02`, `single_root` |
| B | Wet mud | CLOSABLE-ANON | `Ground111/110/108` (scan) + `mud_road` IBL. **No `Mud` material on ambientCG** |
| B | **Standing water surface** | **IMPOSSIBLE** | ⭐ **CONFIRMED, as predicted.** Flat plane + planar reflection |
| B | Gravel | **COVERED-ALREADY** | `Gravel043` + 13 more scanned in family |
| B | Sand | CLOSABLE-ANON | `sand_rocks_small_01` (23.8 MB) |
| B | Soil | CLOSABLE-ANON | `Ground111/110/108` (scan) |
| C | Rusted steel plate | **COVERED-ALREADY** | `Rust004` (procedural) + `Rails001` (scan, new) |
| C | Riveted plate | CLOSABLE-ANON | `MetalPlates001/008` (procedural) |
| C | Corrugated metal | **COVERED-ALREADY** | `CorrugatedSteel009` (scan) + 11 more |
| C | Industrial pipe run | **COVERED-ALREADY** | `modular_industrial_pipes_01` + `modular_pipes` (new) |
| C | Ventilation duct | **COVERED-ALREADY** | `modular_airduct_*` |
| C | Roll shutter door | **COVERED-ALREADY** | `rollershutter_door` |
| C | **Concrete floor, oil stains** | **CLOSABLE-ANON (scanned)** ⭐ | `Concrete047A`, `Concrete048` (scan) |
| C | Wall panel | CLOSABLE-ANON | `modular_factory_facade` — brick + doors + windows + garage |
| C | Chain | CLOSABLE-ANON | `modular_electric_cables` as proxy. **No clean chain asset anywhere** |
| C | Wooden pallet | **COVERED-ALREADY** (crates) | True pallets: `2ccafd822f494dbe89348eeca1908aa2` needs account |
| C | Oil drum | **COVERED-ALREADY** | `barrel_03` + 6 more |
| C | Cable spool | **NEEDS-ACCOUNT** | `0a519c279cf14335af4a71fa0245d79e` |
| C | Machine bed | CLOSABLE-ANON | `old_drill_press`, `drill_press_01`, `old_military_compressor`, `portable_generator` |
| C | Roofing sheet | CLOSABLE-ANON | `CorrugatedSteel001` |
| C | Roof truss | **NEEDS-ACCOUNT** | `4cc44fc1b4994744ba15094bb52047c4` (251 k faces) |
| C | Catwalk | **NEEDS-ACCOUNT** | `246a4c7ca47442d4a74761e1b2a19f7d` (2.15 M faces) |
| C | **Gantry / overhead crane** | **CLOSABLE-ANON** ⭐⭐ | `overhead_crane`, 7 322 504 B. **Best anonymous asset in the sweep** |
| C | Stair / ladder | **COVERED-ALREADY** | `wooden_ladder` + `modular_fire_escape` (new) |
| C | Wall lamp / caged sconce | **COVERED-ALREADY** | `industrial_caged_sconce`, `caged_hanging_light` + 5 more |
| C | **Factory window (wired/broken)** | **NEEDS-ACCOUNT** (partial) | `c60a6fe181e1482d96f9412a20c4a390`. No wired-glass asset on any host |
| C | Rusted I-beam | CLOSABLE-ANON (composed) | `Rails001` + `modular_fire_escape`. **No I-beam object exists** |
| C | Brick wall | **COVERED-ALREADY** | `Bricks075A`, `Bricks097` + 17 scanned more |
| C | Tiled wall | **CLOSABLE-ANON (scanned)** | `Tiles098` (scan) + 15 more |
| C | Derelict factory shell | **NEEDS-ACCOUNT** | `4e033f90eaaa4e68931af60f0309f537` (1 302 faces) · `cf096a8047cb48ffa66e577d7738ea2a` (1.7 M, SCAN) |
| D | Soviet brick | **COVERED-ALREADY** | `Bricks075A/097` + 17 scanned |
| D | Peeling plaster | **COVERED-ALREADY** | `Plaster007`, `PaintedPlaster017` |
| D | Old window frame | **NEEDS-ACCOUNT** | `c60a6fe181e1482d96f9412a20c4a390` |
| D | **Cast-iron radiator** | **NEEDS-ACCOUNT** ⭐ | `termagroup`'s four scans. **No other host has a radiator at all** |
| D | Wooden floorboards | **COVERED-ALREADY** | `Planks021` + 11 unclaimed scanned |
| D | **Linoleum** | **IMPOSSIBLE** | Sketchfab `by` + `linoleum floor` → **NONE**. `Carpet015` is a substitute, not linoleum |
| D | Stove | **COVERED-ALREADY** | `barrel_stove` + `electric_stove`, `scandinavian_masonry_heater` (new) |
| D | Enamelware | **COVERED-ALREADY** | `pot_enamel_01` |
| D | **Samovar** | **NEEDS-ACCOUNT** ⭐ | `f428aa1644724b61895f1287b5a8db93`. Sketchfab-only class |
| D | Curtains | **NEEDS-ACCOUNT** | `0d672a10acf94737ba672b4f747f9c97`; `Fabric045` (scan) for the material |
| D | Ceiling rose | **NEEDS-ACCOUNT** | `77d1ca1418434c78b15f3b17a27cdb99` (SCAN) |
| D | Damp concrete | CLOSABLE-ANON | `Concrete047A`, `Ground111` + `teufelsberg_inner` IBL |
| D | Rusted water-tank interior | **NEEDS-ACCOUNT** | `cfc37d0aff454f29a27c8ab3325f445b` |
| D | Iron handrail | **NEEDS-ACCOUNT** | `a419edddce534968937313dcff8429e7` |
| D | Caged bulb | **COVERED-ALREADY** | `caged_hanging_light`, `pull_chain_light_socket` |
| D | Stair balustrade | CLOSABLE-ANON | `modular_fire_escape` (4 792 454 B) |
| D | **Soviet housing block** | **CLOSABLE-ANON** ⭐ | `modular_urban_apartments_facade`, 16 217 894 B |
| D | Tower interior | **NEEDS-ACCOUNT** ⭐ | `e70bf7f911984b4385e335ab294e028b` (SCAN, 967 k faces) |
| E | Night / overcast / rain sky HDRIs | **CLOSABLE-ANON** | 10 already on disk + 26 probed. ⭐ `satara_night` is a *skied* night |
| E | **Night IBL for the bare orbs** | **CLOSABLE-ANON** ⭐ | `street_lamp_1k.hdr`, 1 779 341 B |
| E | **Night interior IBL** | **CLOSABLE-ANON** ⭐ | `small_empty_room_2`, `unfinished_office_night`, `vignaioli_night` |
| E | Wet-asphalt IBL | **IMPOSSIBLE as a dedicated asset** | No wet-asphalt IBL exists. ⭐ **But zero bytes needed**: `Asphalt031/033` on disk, drive roughness down at import. **A material parameter, not a download** |
| E | Overcast urban night photo-scan | **NEEDS-ACCOUNT** | `6fbb2f4999e84adc86687e6833322ff2` (SCAN, 3Dystopia) |
| E | Puresky industrial sky | CLOSABLE-ANON | `industrial_sunset_02_puresky` — 1 075 650 B, smallest in the set |

### 5.1 The verdict, counted

| | Count |
|---|---|
| **COVERED-ALREADY** — stop re-downloading | **24** |
| **CLOSABLE-ANON** — today, CC0, no account, no purchase | **36** |
| **NEEDS-ACCOUNT** — one free Sketchfab account, CC BY attribution | **23** |
| **IMPOSSIBLE** — no asset on any host | **3** (reeds, standing water, linoleum) — plus wet-asphalt IBL, which is a *parameter*, not an asset |
| **Total classes** | **86** |

**Read that as: 60 of 86 classes are closable with zero accounts and zero money today. 23 more need one free account. 3 are genuinely impossible and must be built.** And of the 36 anonymous closables, **17 are genuine photogrammetry** — so "prefer photogrammetry" is *satisfiable* on the anonymous path; it just requires reading `technique` from ambientCG v3 rather than assuming it.

---

## 6. Ready-to-run fetch list

### 6.0 Read this before writing the script — four traps, all measured

1. **ambientCG `get?file=` is a `302` to a per-request-tokenised CDN, and the token is regenerated on every call.** Never hardcode a CDN URL — it is single-use. Always follow redirects. The `get?file=` form below is correct and stable.
2. **ambientCG sizes come from API v3, not v2.** `api/v2/full_json?id=…&include=downloadData` returns `200` with a **reduced record and no `downloadData` key** — the `include` is silently ignored. Use `api/v3/assets?id=<ID>&include=id,title,technique,downloads`, and note that `downloads` is an **array**.
3. **Poly Haven's `.gltf` is a manifest, not the asset.** The mesh is the `.bin` plus Nx JPG, and the `.bin` is served from the **`8k`** folder even at the `1k` tier (identical md5 at every tier). **The §6.3 URL alone yields a broken mesh.** The include set must be read from `api.polyhaven.com/files/<id>` at `gltf → 1k → gltf → include`. File counts and byte totals below already include the `.gltf` itself plus every include file.
4. **Size-verify every file after download.** Every byte figure here is from a live API this pass, and every one is a *target*, not an observation.

**Rate limits — all measured, all 0 × 429:** Poly Haven ≈ 5.7 req/s (use 250 ms sleeps). ambientCG ≈ 0.9 req/s at 1 100 ms (the earlier run used 1 500 ms; 1 100 ms was clean across 40+ calls). Sketchfab search: 0 × 429 with 300 ms. **Free space on `E:` is 46 972 510 208 B (43.7 GB); the total below is 573.18 MB — 1.3 % of free space.**

**Reuse the existing script.** `_staging\build\fetch_scans.ps1` already handles redirect-following, the per-file size check and the never-fetch-twice guard. Extend it; do not rewrite it.

### 6.1 Batch A1 — ambientCG, 19 assets, 163 391 733 B (155.82 MB)

All 19 are **`surface-photogrammetry`** — this batch was filtered on `technique`, which is the whole point. URL form: `https://ambientcg.com/get?file=<ID>_1K-JPG.zip`. Destination: `E:\GNight\_staging\downloads\ambientcg\materials\`.

| AssetID | Name | technique | Expected B | `get?file=` |
|---|---|---|---|---|
| `Moss001` | Moss 001 | surface-photogrammetry | 11 020 175 | `https://ambientcg.com/get?file=Moss001_1K-JPG.zip` |
| `ScatteredLeaves009` | Scattered Leaves 009 | surface-photogrammetry | 10 947 905 | `https://ambientcg.com/get?file=ScatteredLeaves009_1K-JPG.zip` |
| `ScatteredLeaves008` | Scattered Leaves 008 | surface-photogrammetry | 9 697 948 | `https://ambientcg.com/get?file=ScatteredLeaves008_1K-JPG.zip` |
| `Bark014` | Bark 014 | surface-photogrammetry | 8 700 607 | `https://ambientcg.com/get?file=Bark014_1K-JPG.zip` |
| `Bark012` | Bark 012 | surface-photogrammetry | 10 336 310 | `https://ambientcg.com/get?file=Bark012_1K-JPG.zip` |
| `Ground111` | Ground 111 | surface-photogrammetry | 9 761 806 | `https://ambientcg.com/get?file=Ground111_1K-JPG.zip` |
| `Ground110` | Ground 110 | surface-photogrammetry | 10 415 140 | `https://ambientcg.com/get?file=Ground110_1K-JPG.zip` |
| `Ground108` | Ground 108 | surface-photogrammetry | 9 835 610 | `https://ambientcg.com/get?file=Ground108_1K-JPG.zip` |
| `Concrete047A` | Concrete 047 A | surface-photogrammetry | 8 614 118 | `https://ambientcg.com/get?file=Concrete047A_1K-JPG.zip` |
| `Concrete048` | Concrete 048 | surface-photogrammetry | 7 536 748 | `https://ambientcg.com/get?file=Concrete048_1K-JPG.zip` |
| `DiamondPlate009` | Diamond Plate 009 | surface-photogrammetry | 9 774 915 | `https://ambientcg.com/get?file=DiamondPlate009_1K-JPG.zip` |
| `Rails001` | Rails 001 | surface-photogrammetry | 8 707 061 | `https://ambientcg.com/get?file=Rails001_1K-JPG.zip` |
| `Fabric045` | Fabric 045 | surface-photogrammetry | 9 237 703 | `https://ambientcg.com/get?file=Fabric045_1K-JPG.zip` |
| `Carpet015` | Carpet 015 | surface-photogrammetry | 9 924 897 | `https://ambientcg.com/get?file=Carpet015_1K-JPG.zip` |
| `Pathway002` | Pathway 002 | surface-photogrammetry | 5 383 897 | `https://ambientcg.com/get?file=Pathway002_1K-JPG.zip` |
| `Grate002` | Grate 002 | surface-photogrammetry | 5 234 045 | `https://ambientcg.com/get?file=Grate002_1K-JPG.zip` |
| `WoodChips002` | Wood Chips 002 | surface-photogrammetry | 5 943 056 | `https://ambientcg.com/get?file=WoodChips002_1K-JPG.zip` |
| `StickSet001` | Stick Set 001 | surface-photogrammetry | 3 759 119 | `https://ambientcg.com/get?file=StickSet001_1K-JPG.zip` |
| `Tiles098` | Tiles 098 | surface-photogrammetry | 8 560 673 | `https://ambientcg.com/get?file=Tiles098_1K-JPG.zip` |

**Optional extras if the plank floorboards matter** (all confirmed `surface-photogrammetry` by `id`; individual sizes not probed — see §8.3): `Planks009`, `Planks022`, `Planks028`, `Planks029S`, `Planks029L`, `Planks032`, `Planks038`, `Planks039`, `Wood033`, `Wood092`, `WoodChips003`, `Gravel030`–`Gravel043`, `Bricks022`–`Bricks029`, `Bricks072`–`Bricks079`, `Pathway001`/`003`/`004`, `Concrete013`/`018`/`025`/`037`–`040`/`045`, `Tiles027`/`038`/`039`/`073`/`115`–`117`/`130`/`131`, `Ground019`–`Ground111`, `Rock018`–`Rock064`, `Footsteps001`/`002`, `Logs001`, `Wicker013`, `TreeEnd004`/`005`.

### 6.2 Batch A2 — Poly Haven HDRIs, 26 assets, 42 781 839 B (40.80 MB)

URL form: `https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/<id>_1k.hdr`. **Single file each, no include set, no redirects** — the easiest batch in the plan. Destination: `E:\GNight\_staging\downloads\polyhaven\hdri\`.

| File | Files | Expected B | md5 |
|---|---|---|---|
| `street_lamp_1k.hdr` | 1 | 1 779 341 | `ee2092411457ca1953b0937456d27f45` |
| `night_bridge_1k.hdr` | 1 | 1 442 264 | `901a322e12e025b18822efdaf79e08dd` |
| `winter_evening_1k.hdr` | 1 | 1 507 642 | `1cc3fc8435f186aa25e0f9b7abd315cf` |
| `kloppenheim_04_1k.hdr` | 1 | 1 665 034 | `167cf9b3a6a81a9125a8bd40ce9e3bdd` |
| `kloppenheim_07_1k.hdr` | 1 | 1 666 505 | `168da9f0bf4310eb845a40c26fa26196` |
| `satara_night_1k.hdr` | 1 | 1 873 456 | `da2e04a21cd271bd198d13cbc56ded4e` |
| `qwantani_night_1k.hdr` | 1 | 1 698 847 | `43fa67aefbab78001961df85f9c3f89d` |
| `moonless_golf_1k.hdr` | 1 | 1 672 754 | `da9edde9ad39465900a7935dc15ab8d7` |
| `narrow_moonlit_road_1k.hdr` | 1 | 1 727 787 | `620fbdc5f27b3c16b403c09da72a9d9a` |
| `solitude_night_1k.hdr` | 1 | 1 787 264 | `2b53518f02dcb69bfbf0d6229ce3c9a7` |
| `vignaioli_night_1k.hdr` | 1 | 1 702 679 | `e5fd5d590991bc830c6340dee46ba1a8` |
| `small_empty_room_2_1k.hdr` | 1 | 1 477 109 | `6ef5a8c89ec36091cbc1547e5e5c96b7` |
| `unfinished_office_night_1k.hdr` | 1 | 1 417 086 | `8bfa3cc1a920d71a40d8d2837d7bfbd0` |
| `metro_noord_1k.hdr` | 1 | 1 745 415 | `341b0e5c1af242131ef9373137971e24` |
| `teufelsberg_inner_1k.hdr` | 1 | 1 707 455 | `c13e217a606bbcc1ddf49039341265c2` |
| `overcast_soil_1k.hdr` | 1 | 1 650 749 | `064f43a150b2d956e500dda95d64290f` |
| `mud_road_1k.hdr` | 1 | 1 581 783 | `6651beac8bc6656e60b826783e1a531b` |
| `urban_street_01_1k.hdr` | 1 | 1 840 705 | `69ac95ef4aa6192317650a30a73d509e` |
| `limehouse_1k.hdr` | 1 | 1 628 631 | `94a3294a9c8b4e0f13753b141bc85565` |
| `rural_graffiti_tower_1k.hdr` | 1 | 1 654 212 | `7a7f3cab9912e7fc86cd14cc68c84241` |
| `smelting_tower_01_1k.hdr` | 1 | 1 659 616 | `f2ef2694018ea7715c0725342513e64d` |
| `industrial_sunset_02_puresky_1k.hdr` | 1 | 1 075 650 | `cd08a2898d4ad890e5f17d94214a6dd7` |
| `pond_1k.hdr` | 1 | 1 862 636 | `c4122c00d04f344c43b7fb59e3bccdcd` |
| `tiergarten_1k.hdr` | 1 | 1 677 230 | `d58a4fc43686a8925b9c676b1166bcab` |
| `rooftop_night_1k.hdr` | 1 | 1 624 479 | `c812bf5033f4b57c0f769a71267471d4` |
| `modern_buildings_night_1k.hdr` | 1 | 1 655 510 | `3067e8d9e8e961e6a11ff45c055a5fbd` |

### 6.3 Batch A3 — Poly Haven models, 102 assets, 394 849 009 B (376.56 MB)

Destination: `E:\GNight\_staging\downloads\polyhaven\models\<id>\`. Per model, fetch the `gltf → 1k → gltf` leaf from `api.polyhaven.com/files/<id>` and take the manifest plus every `include` entry. **`files` and `bytes` below already include the `.gltf`.**

| Asset id | Files | Expected B | md5 of .gltf |
|---|---|---|---|
| `overhead_crane` | 7 | 7322504 | `b68b869d62ca8797d7060ed2b7b76ac1` |
| `modular_factory_facade` | 16 | 17253513 | `0633b294fcc02eac73cfd7be32ab5dce` |
| `modular_urban_apartments_facade` | 13 | 16217894 | `81f4252c7816d0e93149c1ca814134ff` |
| `modular_fire_escape` | 7 | 4792454 | `498464ece6337d8a5fad13b2c52b9a8f` |
| `modular_electricity_poles` | 7 | 12274307 | `5c596896d092dfe96b490910f4422743` |
| `modular_electric_cables` | 7 | 5936112 | `452d8189381a17d02467785ec1691f2b` |
| `modular_pipes` | 7 | 5707819 | `993502b4d8c371bc38a03cba6d6f4008` |
| `modular_pipes_plastic_01` | 4 | 3095246 | `419e42f829f3a4e80ebfa724c2a3a0ca` |
| `modular_metal_gutter` | 4 | 2192810 | `fda9803bb7b7f2d639efa8633469439b` |
| `modular_wooden_pier` | 7 | 7820801 | `5a5c75c7711b8804c680970a60bd382f` |
| `metal_trash_can` | 7 | 4979502 | `c322802832a61ad7b17711dfbbc52e6b` |
| `fire_hydrant` | 7 | 5500554 | `85c3205fe0cdb2b23390ee1205d035c3` |
| `gate_latch_01` | 4 | 2073810 | `1d19f6449fa8e12f09a633c5340cf34a` |
| `water_manhole_cover` | 4 | 2329239 | `a8efd69493f5919ca44b2e56df448500` |
| `power_box_01` | 4 | 2721226 | `9fbd7f7049a13eb25213f5038c1ef42c` |
| `folding_wooden_stool` | 4 | 2265090 | `a19174156f8a643c4f2cb14345beb204` |
| `outdoor_table_chair_set_01` | 7 | 1235554 | `e5f81fc86b52135f5a5897a51b859b07` |
| `wooden_picnic_table` | 7 | 4303197 | `6da01f8a75e559f356b494059f7b0eda` |
| `security_light` | 4 | 2383856 | `727025a49f3ccbbf14905b577190932b` |
| `korean_public_payphone_01` | 4 | 5573641 | `5a7561a8727669c9421eab9693c4dec2` |
| `security_camera_01` | 4 | 1754580 | `e155ea9e3cd650c89904abd79b07a54c` |
| `large_castle_door` | 4 | 3264895 | `40c7debfb0e9f51826b294d642bc0bfe` |
| `grass_bermuda_01` | 4 | 1417618 | `a1bdd74118d2387a42dba4f605226f87` |
| `grass_medium_01` | 4 | 3037989 | `28dd8247f3faa749bf87a0b84be01e7e` |
| `moss_01` | 4 | 902622 | `1baba498fd3936673609dda5ecfe960a` |
| `fern_02` | 4 | 1139462 | `cf276874d37bfb73c299504a6b355b77` |
| `shrub_01` | 4 | 6874632 | `4ac1312e5ea687b321b78382f5f209c8` |
| `shrub_02` | 4 | 1958342 | `8f7254d279c0c49c0b3edfe260aa5c86` |
| `shrub_03` | 4 | 1621497 | `2c1ef10ff17e23f81d29c851d1409c9a` |
| `shrub_04` | 4 | 1904632 | `eba22f7e018dd3d9ed951150c2092f17` |
| `tree_stump_01` | 4 | 3936881 | `fedfc620634a8dbaf6345413b13abe1a` |
| `tree_stump_02` | 4 | 4466538 | `b2344d2dfc9f0a00d82cdea8aee84c7a` |
| `root_cluster_01` | 4 | 9450281 | `a19d94111afa0b2dd7a480ac928f4adc` |
| `root_cluster_02` | 4 | 13942435 | `f43d7caa6ef088ff70d924d239b8a5d7` |
| `bark_debris_01` | 4 | 8060135 | `fb8033c97ecda56330815ca1e8d944ae` |
| `dry_quiver_leaf` | 4 | 4484425 | `038fe7b176581a32befb2c9fb8ee646e` |
| `dead_quiver_branch_02` | 4 | 2206538 | `0a6eb67a8b01ee477ef1f5d89c77d2b9` |
| `dead_quiver_trunk` | 4 | 2267556 | `c51327370de65114dbab13686deb3f07` |
| `dead_tree_trunk_02` | 4 | 4904076 | `c16595a5951634914898e1eb6bb0ed3d` |
| `nettle_plant` | 4 | 2467115 | `474e138cdee694335ca4270ac43f9d49` |
| `weed_plant_02` | 4 | 2039331 | `7716ffcf325cbec5c433085a0c0e5f1f` |
| `rock_moss_set_01` | 4 | 1927078 | `75113cc1c21806cca5d8badad4737af7` |
| `boulder_01` | 4 | 5769213 | `26e2eef4a1f68c9557c65cd375b21d6c` |
| `sand_rocks_small_01` | 4 | 23808396 | `b6c774681b156d8e969c81e263f6c7ff` |
| `quiver_tree_01` | 7 | 8875401 | `0899227b1eeee2f8cbaf2e4693fc7ded` |
| `rock_07` | 4 | 2181109 | `2bdb563c126a9d284e60e94951759e2f` |
| `pine_sapling_small` | 7 | 21879897 | `237a7672645631550ae571743aa9f55b` |
| `hanging_industrial_lamp` | 7 | 3243654 | `59baa7ef17a7696ac26bc5bd70fbb3df` |
| `industrial_wall_sconce` | 6 | 1841451 | `39c1dd9ad11422e3a55673989c150270` |
| `industrial_wall_lamp` | 9 | 3778230 | `3e6245e63698d5b7aef862280ec77d74` |
| `industrial_pipe_lamp` | 6 | 2408199 | `d8bbade589e987381efdab60b09edfa8` |
| `mounted_fluorescent_lights` | 6 | 1864362 | `88af3c716ac36b280c60579f4b015119` |
| `metal_tool_chest` | 5 | 2359343 | `21cb18a2e84ed49f23a98578c543e5ad` |
| `metal_toolbox` | 5 | 2746835 | `bffa3fc13c4599e731df432257f11e3a` |
| `tool_cart` | 5 | 3172460 | `ee595e0f3abd65a685266c11574cbc2f` |
| `industrial_storage_cart` | 5 | 2637620 | `00a94d9dff97c2c18c7c37764f812d6c` |
| `worn_metal_rack` | 5 | 2009106 | `1e6ab13765080f11751b2843e2e4c321` |
| `steel_frame_shelves_02` | 5 | 540263 | `2721da90ac0e6857d58b15ec06c7470e` |
| `steel_frame_shelves_03` | 8 | 3563231 | `e389462d732290668ee1e33475afcd8d` |
| `wooden_crate_02` | 5 | 2236220 | `a69eb62fd20e6badb6bb56f052930e06` |
| `plastic_crate_01` | 5 | 3188865 | `af44f97630da80a640c5e6d70e72c56b` |
| `wooden_barrels_01` | 11 | 7490847 | `1228b95423a5430d74d238284fad724e` |
| `oil_tin` | 5 | 2088737 | `90dac4e0c1a9f26c6ff5da8e0336dfa6` |
| `small_oil_can_01` | 5 | 934926 | `004db75c2aaedefd13a05e3254c1a58f` |
| `metal_jerrycan` | 5 | 3034558 | `bd328cec77ebf1c6889abba620abc4b6` |
| `can_rusted` | 5 | 2113689 | `7c889968e168cac6b98bf4b08af35fd9` |
| `old_military_compressor` | 5 | 4432728 | `eb92a9fa3a1647eaca63a895e97699de` |
| `drill_press_01` | 5 | 4033544 | `d0c8a1129283a4554983dcff450d8ccc` |
| `old_drill_press` | 5 | 2352717 | `7173042722bfaa9c4f832baf3d821b01` |
| `ladder_sectioned_01` | 5 | 2572183 | `32b611a28cddb9bc4e4d1081a93e3f64` |
| `wooden_ladder_02` | 5 | 2336660 | `0b751a899654330ba1749b737f2e94ef` |
| `rusted_hacksaw` | 5 | 2156988 | `4538aa796ccf9c05a960d1ad8f6ad57c` |
| `rusted_spade_01` | 5 | 2423156 | `491c4e090b3e836c79a3c954ba3ee213` |
| `crowbar_01` | 5 | 1588321 | `b3cc9d75cecb82956227a4449c02921a` |
| `pipe_wrench` | 5 | 3015153 | `b15215e590b08501397b3303c17c236e` |
| `bolt_cutters_01` | 5 | 2497631 | `4757574f29683f2d7fff9f8d4602207e` |
| `plastic_container` | 5 | 1340359 | `d5a9f60f1bea1378eb5d61e942cb0486` |
| `cardboard_box_01` | 5 | 2168437 | `84572b118cc3640acdd9e978869bb3ee` |
| `portable_generator` | 6 | 3434440 | `13c2380487daae6726443b9f38dd7e53` |
| `concrete_cat_statue` | 5 | 3098337 | `18b2270606be6fdca04c2f876274e673` |
| `horse_statue_01` | 5 | 1283596 | `3cca65f1d964c30947ca3c473ddbadff` |
| `lion_head` | 5 | 3200423 | `28b0ea6cfa4e154b4559ce2eb01acff7` |
| `trashbag` | 5 | 1699464 | `c29158e170beeeb6bb518fe8d4407fe5` |
| `industrial_pastic_container` | 5 | 1567997 | `f95dffa23ce23811fc30ca095d540462` |
| `electric_stove` | 5 | 2045696 | `1ec96abe416e022f792ace742d33947a` |
| `scandinavian_masonry_heater` | 5 | 2460446 | `4536c2353acebadfa04ea4b7508dc8cd` |
| `vintage_electric_kettle` | 5 | 2387109 | `2b916b831d913ba1785a8b08ab2f0f61` |
| `antique_ceramic_vase_01` | 5 | 525941 | `b5a82c883c3a29b54eccd2f8400bd479` |
| `tea_set_01` | 5 | 2282591 | `157b3a5ace1f2dfd4419789ff4180c59` |
| `spinning_wheel_01` | 5 | 2125427 | `7cafc1cb742c3498a693669b1d7075c9` |
| `standing_picture_frame_01` | 8 | 447425 | `c2a8d1f0a22e5678c531a1d07ed7841c` |
| `wall_clock` | 6 | 1564880 | `86c50202813c717074d1bc72ddad9109` |
| `old_bed_frame` | 5 | 4041628 | `c89bd90f816adc4a0ef7af72d868be51` |
| `painted_wooden_cabinet` | 5 | 1861779 | `43f7a37a61773dadbafd46ab51b97c9e` |
| `vintage_cabinet_01` | 9 | 2870976 | `754cfb6f79559dbd0eb3c1ccbf364e3b` |
| `drawer_cabinet` | 5 | 1143429 | `4ee75e02d0a2c383c61950c614d78cf8` |
| `vintage_wooden_drawer_01` | 5 | 759801 | `bb2f412c8e0633179a29f442d396a581` |
| `modified_thermos` | 5 | 2329536 | `cc5db1dadb04f002ee383bd9c93cbd8d` |
| `standing_chalkboard_01` | 8 | 2617256 | `7cdb491ebdea655db8402f7d6fc817c6` |
| `wooden_military_crate` | 5 | 3045519 | `a6dc6b8e8519a115e8481d9a1c9525cf` |
| `korean_fire_extinguisher_01` | 11 | 1618310 | `842e3c682b1bd286ba90af70848a0fbf` |
| `pot_enamel_01` | 5 | 1744727 | `84ddd8d2e210d11788dbcb1670b0e530` |

**Grouped by what they buy** (so main thread can stage imports):

- **A — park structure (19):** `modular_factory_facade`, `modular_urban_apartments_facade`, `modular_fire_escape`, `modular_electricity_poles`, `modular_electric_cables`, `modular_metal_gutter`, `metal_trash_can`, `fire_hydrant`, `gate_latch_01`, `water_manhole_cover`, `power_box_01`, `folding_wooden_stool`, `outdoor_table_chair_set_01`, `wooden_picnic_table`, `security_light`, `korean_public_payphone_01`, `security_camera_01`, `large_castle_door`, `concrete_cat_statue`
- **B — nature (25):** `grass_bermuda_01`, `grass_medium_01`, `moss_01`, `fern_02`, `shrub_01`–`04`, `tree_stump_01/02`, `root_cluster_01/02`, `bark_debris_01`, `dry_quiver_leaf`, `dead_quiver_branch_02`, `dead_quiver_trunk`, `dead_tree_trunk_02`, `nettle_plant`, `weed_plant_02`, `rock_moss_set_01`, `boulder_01`, `sand_rocks_small_01`, `quiver_tree_01`, `rock_07`, `pine_sapling_small`
- **C — factory (37):** `overhead_crane` ⭐, `modular_pipes`, `modular_pipes_plastic_01`, `hanging_industrial_lamp`, `industrial_wall_sconce`, `industrial_wall_lamp`, `industrial_pipe_lamp`, `mounted_fluorescent_lights`, `metal_tool_chest`, `metal_toolbox`, `tool_cart`, `industrial_storage_cart`, `worn_metal_rack`, `steel_frame_shelves_02/03`, `wooden_crate_02`, `plastic_crate_01`, `wooden_barrels_01`, `oil_tin`, `small_oil_can_01`, `metal_jerrycan`, `can_rusted`, `old_military_compressor`, `drill_press_01`, `old_drill_press`, `ladder_sectioned_01`, `wooden_ladder_02`, `rusted_hacksaw`, `rusted_spade_01`, `crowbar_01`, `pipe_wrench`, `bolt_cutters_01`, `plastic_container`, `cardboard_box_01`, `portable_generator`, `trashbag`, `industrial_pastic_container`, `modular_wooden_pier`
- **D — tower + home (21):** `electric_stove` ⭐, `scandinavian_masonry_heater`, `vintage_electric_kettle`, `antique_ceramic_vase_01`, `tea_set_01`, `spinning_wheel_01`, `standing_picture_frame_01`, `wall_clock`, `old_bed_frame`, `painted_wooden_cabinet`, `vintage_cabinet_01`, `drawer_cabinet`, `vintage_wooden_drawer_01`, `modified_thermos`, `standing_chalkboard_01`, `wooden_military_crate`, `korean_fire_extinguisher_01`, `pot_enamel_01`, `concrete_cat_statue`, `horse_statue_01`, `lion_head`

### 6.4 Batch A4 — the account-gated list, held ready

Not in the total, because it needs one free account. 23 classes, all **CC BY**, so the obligation is a credit line in a `THIRD_PARTY.md` beside the 5 CC BY birches already tracked. The 17 highest-value uids, all re-confirmed `lic=by` / `dl=True` this pass:

| Class | uid | Faces | Uploader |
|---|---|---|---|
| **Drinking fountain** | `00f52c7479d84886ae54f94d4161227d` | 785 720 | artfletch |
| **Drinking fountain** | `fde10d1187e64983a70e94217e4f85ee` | 1 646 514 | artfletch |
| **Cab shelter** | `64a1938a6d644af591df52fd6a25e3cc` | 1 314 736 | artfletch |
| **Air-raid shelter** | `ca6cda80412348bba5fad91fa3e5ad82` | 374 347 | artfletch |
| **Salt tower interior** | `e70bf7f911984b4385e335ab294e028b` | 967 469 | artfletch |
| **Ceiling rose** | `77d1ca1418434c78b15f3b17a27cdb99` | 805 523 | artfletch |
| **Cast-iron radiator** ×4 | `cae9c196188245f0923aa298a9b1ab8c`, `b489f06859f440a7a6506c58e5b2e149`, `f100fab40964464a99103ffe53e6b8f5`, `18456a0029a844a2a6c762daa38948da` | 176 706 – 479 802 | termagroup |
| **Samovar** | `f428aa1644724b61895f1287b5a8db93` | 7 412 | hellotaia |
| **Overhead gantry (scanned)** | `76119b46c26f436ba78f4b53c98fc935` | 996 864 | alanUscanga |
| **Elevated catwalk** | `246a4c7ca47442d4a74761e1b2a19f7d` | 2 150 060 | d880 |
| **Sugar factory interior (SCAN)** | `cf096a8047cb48ffa66e577d7738ea2a` | 1 697 203 | grzes19 |
| **Cast-iron railing (SCAN)** | `a419edddce534968937313dcff8429e7` | 987 363 | ATD-London |
| **Rusted water tank** | `cfc37d0aff454f29a27c8ab3325f445b` | 71 445 | Arghanion's PuzzleBox |
| **Victorian gazebo** | `884f710edaa243a0bc6d9fdf4f60aa8c` | 641 597 | lpfeffer |
| **Rusted stump (SCAN)** | `9a55f228811441b3a618dd765aec2bab` | 999 932 | Colin.Greenall |
| **Rubble pile (SCAN)** | `be4004fb62df4f6ab4869e1f7c339867` | 176 202 | Colin.Greenall |
| **Soviet apartment block** | `05229ac1d1f94e6c8cacaad91110c602` | 10 392 | Colin.Greenall |

### 6.5 Total

| Batch | Assets | Expected B | MB | Anonymous? |
|---|---|---|---|---|
| A1 ambientCG materials (all photogrammetry) | 19 | 163 391 733 | 155.82 | ✅ CC0 |
| A2 Poly Haven HDRIs | 26 | 42 781 839 | 40.80 | ✅ CC0 |
| A3 Poly Haven models | 102 | 394 849 009 | 376.56 | ✅ CC0 |
| **TOTAL — run today** | **147** | **601 022 581** | **573.18** | ✅ **no account, no purchase** |
| A4 Sketchfab CC BY | ~20 uid (23 classes) | UNVERIFIED | UNVERIFIED | ❌ free account |
| **Already on disk** | 55 | 221 979 609 | 211.70 | — |
| **Grand total after A1–A3** | 202 | 823 002 190 | 784.88 | — |

**Free space required: 573.18 MB against 43.7 GB free on `E:` — 1.3 %.** Nothing here approaches a storage decision, and every byte is CC0 with no attribution obligation and no purchase. For scale, the largest single model in the batch, `sand_rocks_small_01` at 23 808 396 B, is 4 % of the batch.

---

## 7. What would change the recommendation

- **If the LO grants one free Sketchfab account** → 23 classes open up, including the four most thematically specific finds in the sweep: two scanned drinking fountains, a scanned salt-tower interior, a cast-iron radiator set, and a scanned WW2 air-raid shelter. Still **zero purchases**; the cost is a CC BY credit line.
- **If `3d.si.edu` comes back** → worth one re-probe. It is the only CC0 host that would deliver *museum-object* scans, and the natural home for a samovar, a radiator or a cast-iron drinking fountain with real provenance. But no part of §6 waits on it, and the outage page says *"temporarily"* without a date.
- **If reeds, standing water or linoleum become a hard requirement** → they leave the asset pipeline. Reeds and linoleum are buildable; standing water is not buildable as a *scan*, and the existing WON'T-FIX reasoning in `AGENTS.md` §4 item 14 is correct and should stay.

## 8. `UNVERIFIED` register

Named rather than guessed, per the project's standing rule.

1. **Byte size for every Sketchfab candidate in §4.** `archives: null` on the anonymous `/v3/models/<uid>`; `/v3/models/<uid>/download` → `401`. Needs an authenticated token. `faceCount` is the substitute signal.
2. **The exact CC BY *version* on Sketchfab.** The API gives `slug: "by"`, `label: "CC Attribution"`. I could **not** confirm from the model page that this is 4.0 rather than 3.0 — `sketchfab.com/3d-models/<uid>` returns **`202` with a 0-byte body** to a non-browser client. Immaterial to the bar (both are commercial-permissive with attribution) but it belongs in `THIRD_PARTY.md` as *4.0-or-3.0-until-checked*.
3. **Optional-extra ambientCG sizes in §6.1.** The plank / `Ground*` / `Bricks*` / `Tiles*` / `Concrete*` / `Rock*` / `Gravel*` extras are confirmed `surface-photogrammetry` by `id` and `technique`, but their individual `size` values were not probed. The working call is in §6.0 trap 2.
4. **OpenHeritage3D.** Reachable (`200`) but not swept. Licence mix and download route unexamined.
5. **Clemson University 3D collection.** `digital.library.clemson.edu/digital/collection/3d` → **HTTP 000**, connection failed from this machine. It holds historic-building laser scans and could be relevant; *unreachable* is not the same as *empty*.
6. **Objaverse bulk routes.** The HF resolve paths I tried (`glbs.zip`, `object-paths.csv`) both returned **404**; split-archive paths were not enumerated. The other lane's 9 verified records are the working reference and were deliberately not re-litigated.
7. **Whether `3d.si.edu`'s outage is global or edge-local.** My evidence is a `200` from `robots.txt` and a `403` from every other path *from this machine*. It does not prove the site is down for everyone.
8. **`Planks021`'s own technique string.** It is in the photogrammetry list and is recorded as already downloaded, but I did not confirm its individual v3 `technique`.

## 9. Reproducing this

Three scripts, ~250 lines total, all read-only. Working forms (the trap list in §6.0 is the important part):

```powershell
# Poly Haven — asset id -> exact file set and byte total
#   note: gltf -> 1k -> gltf -> {url,size,md5,include:{...}}   (NOT include=downloadData)
$j  = Invoke-RestMethod "https://api.polyhaven.com/files/$id" -Headers @{'User-Agent'='GNightAssetFetcher/1.0'}
$leaf = $j.gltf.'1k'.gltf
$bytes = $leaf.size + (($leaf.include.PSObject.Properties | ForEach-Object { [int64]$_.Value.size }) | Measure-Object -Sum).Sum

# ambientCG — id -> zip size AND the photogrammetry filter that matters
#   note: v2 full_json silently ignores include=downloadData. v3 is the one that works.
$j = Invoke-RestMethod "https://ambientcg.com/api/v3/assets?id=$id&include=id,title,technique,downloads"
$a = @($j.assets)[0]
$hit = @($a.downloads) | Where-Object { $_.attributes -eq '1K-JPG' }   # <- ARRAY, not a hashtable
"$($a.technique) $($hit.size)"     # technique == 'surface-photogrammetry' is the filter

# Sketchfab — anonymous search, and the licence check that must be a SECOND call
$u = "https://api.sketchfab.com/v3/search?type=models&q=$q&downloadable=true&license=by&count=5&sort_by=-likeCount"
$results = (Invoke-RestMethod $u).results
foreach($r in $results){
  $m = Invoke-RestMethod "https://api.sketchfab.com/v3/models/$($r.uid)"   # slug only lives HERE
  "$($r.name) | $($m.license.slug) | faces=$($m.faceCount) | dl=$($m.isDownloadable)"
}
# -> uploader sweep, the highest-yield route in the whole task
Invoke-RestMethod "https://api.sketchfab.com/v3/models?user=artfletch&count=24"
```

Browser `User-Agent` was required throughout; plain `curl`/`Invoke-RestMethod` default agents were rejected by at least one host. The proxy at `127.0.0.1:4444` was down and unnecessary — every request in this document went out direct.

---

**Standing instruction for the next pass, in one line:** fetch A1–A3 (147 assets, 573.18 MB, all CC0, no account) and the lamp-post defect becomes an import fix rather than a sourcing problem — but the drinking fountains, radiators, samovars, cab shelter, air-raid shelter, salt-tower interior and ceiling rose all wait on one free Sketchfab account, and none of them exist anywhere anonymous.

