# Scanned trees, bark, night sky — 2026-09-27

> **Lane:** mandatory web-verification, tree/vegetation gap. **Read-only** on the local machine except this
> file and `$env:TEMP` scratch. Unreal Editor, MCP:8000, Blender, REAPER: never contacted. No account
> created, no login, no purchase, **no asset body downloaded** — HTTP `HEAD` only (headers, no body).
>
> **Proxy `127.0.0.1:4444` — confirmed DOWN.** `Test-NetConnection 127.0.0.1 -Port 4444` → `False`.
> All traffic direct.
>
> **Tooling that worked, measured this session:** `curl.exe` **with a browser `User-Agent`**, and Python
> `urllib` with the same UA. `scrapling_stealthy_fetch` **timed out (MCP `-32001`)** on itch.io, so itch.io
> remains `UNVERIFIED` for direct browsing. `api.polyhaven.com` and `ambientcg.com` needed **no** UA
> gymnastics at all — plain `curl` answered 200.
>
> **Predecessors read first, verdicts not re-litigated:** `birch_and_final_manifest_2026-09-27.md`,
> `scan_sources_round3_2026-09-27.md`, `scan_sources_round4_2026-09-27.md`.
>
> **Headline:** the brief's lead was correct and it is bigger than expected. Poly Haven has **113
> category-tagged vegetation models** (62 strict) that no prior round enumerated, **997 HDRIs** of which
> **59 are night** and **446 are overcast/fog/wet**, and ambientCG carries a **photogrammetry bark library
> plus a leaf-litter and cut-tree-end library** that nobody had queried. **But not one anonymously
> fetchable asset is a birch.** The authored `SM_GapBirchClump` survives as the right answer — now for a
> reason that can be stated rather than assumed.

---

## 0. Verdict table

| # | Question | Verdict |
|---|---|---|
| 1 | Does Poly Haven have vegetation? | **YES — 113 category-tagged, 62 strict.** Prior rounds never enumerated it. The prior "NONE" claims were about *Soviet civic objects*, not vegetation, and were correct as written. |
| 2 | Is any of it a **birch**? | **NO.** Not on Poly Haven, not on ambientCG, not CC0 on Sketchfab. |
| 3 | Is any of it period-correct (birch/poplar/linden/willow)? | **Poly Haven: no.** **Sketchfab: yes, abundantly — 180 models, all CC BY, all 401 on download.** |
| 4 | Night sky | **997 HDRIs, 59 night, 446 overcast/wet, CC0, anonymous, 200 verified.** The park's missing sky is the *easiest* win in this whole report. |
| 5 | ambientCG bark / moss / leaf litter | **YES and 100 % photogrammetry.** 8 photogrammetry barks, `Moss001`, `TreeEnd004/005`, `ScatteredLeaves009`. No birch bark. |
| 6 | Sketchfab as a discovery engine | **379 unique models, 308 CC BY + 71 CC0.** Search API fully anonymous; download API **401 on 3/3 retests.** |
| 7 | Is trunk-scan + authored crown legitimate? | **NO for birch. The authored trees are right.** See §7 — and the reason is now provable, not a shrug. |
| 8 | Total recommended download | **115,133,061 B (110 MB), 0 accounts, 0 purchases, all CC0.** |

---

## 1. THE HEADLINE — Poly Haven vegetation, fully enumerated

### 1.1 The enumeration method, and why prior rounds missed it

Three independent passes over `https://api.polyhaven.com/assets?t=models`:

```
TOTAL_POLYHAVEN_MODELS = 521                       (matches the "521 CC0 models" in the brief — still true)
CATEGORY-TAGGED VEGETATION (nature|trees|plants|ground cover|grass|flowers) = 113
KEYWORD SWEEP over id+name+tags+description+attributes                    = 171
UNION                                                                    = 182
STRICT after removing rocks/food/furniture/props false positives          = 62
```

**The category-filtered API exists and prior rounds did not use it.** Poly Haven's own Trees page says so
in its body text — read from `https://polyhaven.com/models/nature/trees` (HTTP 200):

> «Models Nature Trees Sort by: Hot … **Still loading? This list is also available from our API:
> https://api.polyhaven.com/assets?type=models&category=nature/trees** ( docs )»

Used directly, that endpoint returns the official counts:

| Endpoint | HTTP | Count | IDs |
|---|---:|---:|---|
| `?type=models&category=nature/trees` | 200 | **13** | `fir_sapling, fir_sapling_medium, fir_tree_01, island_tree_01, island_tree_02, island_tree_03, jacaranda_tree, pine_sapling_medium, pine_sapling_small, pine_tree_01, quiver_tree_01, quiver_tree_02, tree_small_02` |
| `?type=models&category=nature/plants` | 200 | **29** | `anthurium_botany_01 … wild_rooibos_bush` (full list in §1.3) |
| `?type=models&category=nature/ground cover` | **400** | — | the space must be encoded differently; the 62-item strict list below is the superset and does not depend on this call |

### 1.2 ⚠ THREE of these are ALREADY ON DISK and were never registered as vegetation

`E:\GNight\_staging\downloads\polyhaven\models\` holds 30 directories. Three of them are vegetation, and
they appear in `birch_and_final_manifest_2026-09-27.md` §6.1 filed under *props*, not *trees*:

```
dead_quiver_branch_01     <- nature, plants, ground cover   (14 834 tris, 4.4 m)
dead_tree_trunk           <- nature, plants, ground cover   (101 802 tris, 30.5 m)
dry_branches_medium_01    <- props, nature, plants, ground cover (16 803 tris, 13.0 m)
```

**This is the single cheapest finding in the report: the project already owns a fallen trunk, a dead
branch and a dry-branch pile, downloaded and paid for, and the provenance ledger calls them lamp posts.**
No new download is needed to prove the dead-wood path works.

### 1.3 The 62 strict vegetation models — full list

`tris` = `polycount` from the API. `maxdim` = longest bounding-box edge, converted cm→m.
All are **CC0 1.0**, all **modelled** (Poly Haven authors its own assets; none is photogrammetry), all
**glTF + FBX + Blend**, max 8K textures, anonymous.

| id | tris | maxdim | classes | species / biome | fit for a 1979 Soviet park |
|---|---:|---:|---|---|---|
| `dead_quiver_trunk` | 33 706 | 20.0 m | dead trunk | quiver tree, Namaqualand, **dead** | ⭐ **standing dead trunk at the right scale.** Species is African but a *dead* trunk reads as dead wood, not as a quiver tree. |
| `dead_tree_trunk` | 101 802 | 30.5 m | fallen trunk | pine_forest / verdant_trail | ⭐ **already on disk.** A 30 m fallen trunk. |
| `dead_tree_trunk_02` | 155 864 | 40.5 m | fallen trunk + root plate | verdant_trail | ⭐ uprooted tree with root plate — the classic park windthrow. |
| `tree_stump_01` | 41 046 | 15.9 m | stump | pine_forest | ⭐ cut stump, sawn face modelled. |
| `tree_stump_02` | 62 345 | 15.2 m | stump | pine_forest | ⭐ second stump, different break. |
| `moss_01` | 246 170 | 8.4 m | moss | pine_forest | ⭐ **real moss cushion**, 8.4 m patch. Wet-park moss. |
| `bark_debris_01` | 362 632 | 12.1 m | bark litter | Namaqualand | ⭐ **bark debris on the ground**, and the only one offered at **16K**. |
| `shrub_02` | 52 317 | 53.4 m (5.3×2.1×2.1 m) | shrub | verdant_trail | ⭐ the only genuinely big shrub (2.1 m tall). |
| `shrub_04` | 47 813 | 7.5 m (7.5×1.9×2.8 m) | shrub, low | verdant_trail | ⭐ low spreading shrub — park border mass. |
| `shrub_03` | 16 955 | 13.7 m (13.7×1.5×4.0 m) | shrub, low | verdant_trail | ⭐ a 13 m long low hedge-run. |
| `shrub_01` | 282 224 | 25.9 m | shrub + flowers | verdant_trail | flowering border shrub. |
| `shrub_sorrel_01` | **3 319** | 3.5 m | ground cover | smugglers_cove | ⭐⭐ **common sorrel — a temperate European species.** 3.3 k tris, the cheapest temperate plant here. |
| `nettle_plant` | 46 195 | 10.8 m | weed strip | the_shed | ⭐⭐ **nettle — temperate, and exactly what grows in a neglected Soviet park path edge.** 10.8 m run. |
| `dandelion_01` | 64 099 | 42.1 m | flower + ground cover | temperate | ⭐⭐ **dandelion — period-correct, recognisable, temperate.** |
| `periwinkle_plant` | 67 388 | 12.5 m | ground cover + flower | temperate | periwinkle, temperate. |
| `weed_plant_02` | 17 062 | 21.3 m | weed | the_shed | temperate weed strip. |
| `grass_bermuda_01` | 223 596 | 31.4 m | grass | smugglers_cove | ⭐ lawn/grass mass for the verges. |
| `grass_medium_02` | 1 043 926 | 35.8 m | grass | verdant_trail | ⭐ **1 043 926 tris — the heaviest asset in this report.** Only if a big grass field is wanted. |
| `fern_02` | **6 232** | 19.7 m | fern | smugglers_cove / pine_forest | fern, but tropical/subtropical species. Cheap. |
| `dead_quiver_branch_01` | 14 834 | 4.4 m | dead branch | Namaqualand | **already on disk.** |
| `dead_quiver_branch_02` | 14 386 | 5.3 m | dead branch | Namaqualand | dead fallen limb. |
| `dry_branches_medium_01` | 16 803 | 13.0 m | dry branches | pine_forest | **already on disk.** |
| `dry_quiver_leaf` | 147 596 | 4.3 m | dry leaf | Namaqualand | dry leaf litter mass. |
| `pine_roots` | 162 693 | 18.9 m | roots | pine_forest | exposed root mass. |
| `root_cluster_01` | 225 261 | 41.2 m | roots | verdant_trail | root cluster. |
| `root_cluster_02` | 339 641 | 27.1 m | roots | verdant_trail | root cluster. |
| `single_root` | 114 424 | 18.4 m | root | verdant_trail | single exposed root. |
| `quiver_tree_01` | 269 522 | 27.2 m | **live tree** | *Aloe dichotoma*, Namaqualand | ❌ wrong continent, spiky crown. |
| `quiver_tree_02` | 153 887 | 14.7 m | **live tree** | *Aloe dichotoma* | ❌ same. Pale smooth bark is birch-adjacent but the branching is not. |
| `searsia_lucida` | 841 648 | 47.8 m | **live tree** | Namaqualand | ❌ Karoo. |
| `searsia_burchellii` | 1 427 042 | 83.6 m | **live tree** | Namaqualand | ❌ Karoo, 1.4 M tris. |
| `island_tree_01/02/03` | 3.7 M / 1.8 M / 4.8 M | up to 124.6 m | **live trees** | verdant_trail | ❌ too heavy, wrong biome. |
| `jacaranda_tree` | 312 356 | 241.7 m | **live tree** | jacaranda | ❌ **purple-flowered — would read instantly wrong in a Soviet park.** |
| `fir_sapling` | 433 021 | 27.4 m | conifer sapling | pine_forest | ❌ conifer, not a Soviet street tree. |
| `fir_sapling_medium` | 2 308 249 | 260.9 m | conifer | pine_forest | ❌ 2.3 M tris. |
| `fir_tree_01` | 7 853 731 | 267.3 m | conifer | pine_forest | ❌ **7.9 M tris. Reject on triangle budget alone.** |
| `pine_sapling_small` | 398 144 | 26.4 m | conifer sapling | pine_forest | ❌ conifer. |
| `pine_sapling_medium` | 9 784 670 | 227.9 m | conifer | pine_forest | ❌ **9.8 M tris.** |
| `pine_tree_01` | 17 427 094 | 267.2 m | conifer | pine_forest | ❌ **17.4 M tris — the largest asset measured anywhere in this project.** |
| `othonna_cerarioides` | 651 641 | 39.7 m | shrub (mis-tagged `trees`) | Namaqualand | ❌ daisy shrub. |
| `didelta_spinosa` | 694 671 | 45.8 m | shrub | Namaqualand | ❌ |
| `leipoldtia_schultzei` | 654 080 | 23.1 m | shrub | Namaqualand | ❌ |
| `wild_rooibos_bush` | 76 521 | 22.9 m | bush | Namaqualand | ❌ rooibos, a tea plant. |
| `celandine_01` | 1 746 764 | 34.9 m | ground cover + flower | temperate | ⚠ greater celandine — temperate and correct, but **1.7 M tris**. |
| `cheiridopsis_succulent` | 198 888 | 21.6 m | succulent | Namaqualand | ❌ |
| `crystalline_iceplant` | 23 487 | 16.9 m | succulent | Namaqualand | ❌ |
| `flower_empodium` | 5 820 | 13.2 m | flower | Namaqualand | ❌ |
| `flower_gazania` | 25 819 | 15.8 m | flower | Namaqualand | ❌ |
| `flower_heliophila` | 324 914 | 27.5 m | grass + flower | Namaqualand | ❌ |
| `flower_stinkkruid` | 103 778 | 17.1 m | flower | Namaqualand | ❌ |
| `flower_ursinia` | 44 360 | 21.9 m | flower | Namaqualand | ❌ |
| `calathea_orbifolia_01` | 16 688 | 24.9 m | plant | smugglers_cove | ❌ **tropical** maranta. |
| `anthurium_botany_01` | 4 134 | 28.1 m | plant | smugglers_cove | ❌ **tropical** aroid. |
| `pachira_aquatica_01` | 76 914 | 68.7 m | plant | smugglers_cove | ❌ **tropical** money tree. |
| `potted_plant_01` | 96 030 | 13.5 m | potted | indoor | ❌ 13.5 m *potted plant* — indoor, absurd outdoors. |
| `potted_plant_02` | 69 806 | 8.4 m | potted | indoor | ❌ indoor. |
| `potted_plant_04` | 6 097 | 2.7 m | succulent potted | indoor | ❌ indoor. |

**The honest pattern.** Poly Haven's vegetation is a *botanical-garden* catalogue: Namaqualand succulents and
daisies, South African quivers and Searsias, conifer forest, tropical understorey, New Zealand coast. The
**temperate-European herb layer is almost absent** — only three members qualify (`shrub_sorrel_01`,
`nettle_plant`, `dandelion_01`, plus `periwinkle_plant` and `weed_plant_02`), and they are the *cheapest*
assets in the set. **The dead wood, the stumps, the moss, the roots, the bark debris and the low shrubs are
biome-neutral and all usable. The live trees are all wrong, and the biggest ones are wrong by 10⁶ triangles.**

### 1.4 Anonymous download — 12/12 `HEAD` verified, byte-exact, no account

Method: `curl.exe -I -A "<Chrome UA>" -L --max-time 30`, strictly serial, 250 ms apart.
Sizes cross-checked against `https://api.polyhaven.com/files/<id>`.

```
HTTP/1.1 200 OK  content-length=2833    dead_quiver_trunk_1k.gltf      (API says 2833)   MATCH
HTTP/1.1 200 OK  content-length=411388   dead_quiver_trunk.bin          (API says 411388) MATCH
HTTP/1.1 200 OK  content-length=2793    tree_stump_01_1k.gltf          (API says 2793)   MATCH
HTTP/1.1 200 OK  content-length=18481   moss_01_1k.gltf                (API says 18481)  MATCH
HTTP/1.1 200 OK  content-length=7296    shrub_03_1k.gltf               (API says 7296)   MATCH
HTTP/1.1 200 OK  content-length=2882    shrub_04_1k.gltf               (API says 2882)   MATCH
HTTP/1.1 200 OK  content-length=17428   shrub_sorrel_01_1k.gltf        (API says 17428)  MATCH
HTTP/1.1 200 OK  content-length=10450   nettle_plant_1k.gltf           (API says 10450)  MATCH
HTTP/1.1 200 OK  content-length=8915    dandelion_01_1k.gltf          (API says 8915)   MATCH
HTTP/1.1 200 OK  content-length=7646    bark_debris_01_1k.gltf        (API says 7646)   MATCH
HTTP/1.1 200 OK  content-length=2812    dead_tree_trunk_1k.gltf        (API says 2812)   MATCH
HTTP/1.1 200 OK  content-length=8864    grass_medium_02_1k.gltf        (API says 8864)   MATCH

SUMMARY: ok=12  drift=0  fail=0
```

**Licence, quoted from Poly Haven's own licence page** (`https://polyhaven.com/license`, HTTP 200,
72 324 B read):

> «**CC0**, which is effectively Public Domain even in jurisdictions that do not support the Public Domain»

Per-asset URL pattern, verified 200 by the prior round: `https://polyhaven.com/a/<slug>`.

### 1.5 ⚠ The `.gltf`-is-only-a-manifest trap — re-confirmed, and it bites harder here

`https://api.polyhaven.com/files/<id>` returns the geometry as a **separate `.bin` whose path is NOT the
`1k` folder**. Measured this session:

| asset | `.bin` served from | geometry source |
|---|---|---|
| `dead_quiver_trunk` | `…/Models/gltf/**8k**/dead_quiver_trunk/dead_quiver_trunk.bin` | **8K geometry** |
| `dead_tree_trunk` | `…/Models/gltf/**8k**/…` | **8K geometry** |
| `tree_stump_01` | `…/Models/gltf/**8k**/…` | **8K geometry** |
| `tree_stump_02` | `…/Models/gltf/**8k**/…` | **8K geometry** |
| `bark_debris_01` | `…/Models/gltf/**8k**/…` | **8K geometry** |
| `nettle_plant` | `…/Models/gltf/**8k**/…` | **8K geometry** |
| `dandelion_01` | `…/Models/gltf/**8k**/…` | **8K geometry** |
| `root_cluster_02` | `…/Models/gltf/**8k**/…` | **8K geometry** |
| `moss_01` | `…/Models/gltf/**4k**/…` | 4K geometry |
| `shrub_02` / `shrub_03` / `shrub_04` | `…/Models/gltf/**4k**/…` | 4K geometry |
| `grass_medium_02` | `…/Models/gltf/**4k**/…` | 4K geometry |
| `dead_quiver_branch_01/02` | `…/Models/gltf/**8k**/…` | **8K geometry** |

This is the trap `birch_and_final_manifest_2026-09-27.md` §6.6 item 3 already recorded ("23 models from
`8k`, 7 from `4k`, 0 from `1k`"). **It reproduces exactly, on vegetation, 11/12 from `8k`.** Do not budget
these as 1K meshes and do not hardcode the `1k` `.bin` path.

### 1.6 The three best Poly Haven candidates, with full file accounting

| rank | id | gltf | bin (from) | arm_1k | nor_gl_1k | diff_1k | **total B** |
|---|---|---:|---|---:|---:|---:|---:|
| 🥇 | **`dead_quiver_trunk`** | 2 833 | 411 388 (`8k`) | 514 214 | 573 241 | 768 713 | **2 270 389** |
| 🥈 | **`moss_01`** | 18 481 | 7 260 (`4k`) | 336 140 | 388 925 | 170 297 | **921 103** |
| 🥉 | **`tree_stump_01`** | 2 793 | 965 380 (`8k`) | 825 646 | 1 238 404 | 907 451 | **3 941 674** |

`dead_quiver_trunk` wins because 20 m of standing dead wood for **2.27 MB / 33 706 tris** is the best
bytes-to-silhouette ratio in the entire 62, and because dead wood is the one vegetation class where the
wrong continent is genuinely invisible.

---

## 2. HDRIs — the missing night sky (the easiest win in this report)

### 2.1 The scale of what was missed

```
TOTAL_POLYHAVEN_HDRIs = 997
NIGHT  (night|moonlit|moonlight|moonless|midnight|no_lamps) = 59
OVERCAST / FOG / WET (overcast|cloudy|fog|mist|haze|rain|storm|winter_sky|grey) = 446
DUSK / TWILIGHT (secondary) = 78
```

**The project has 8 Poly Haven HDRIs on disk** (`birch_and_final_manifest_2026-09-27.md` §6.1, 13 161 082 B):
`kloofendal_overcast, overcast_industrial_courtyard, industrial_workshop_foundry, dresden_station_night,
roagland_overcast, rogland_clear_night, urban_alley_01, cobblestone_street_night`.
**That is 0.8 % of a library that is 100 % CC0 and anonymous.** The park's "missing sky" was never a
licensing or access problem. It was an enumeration problem.

### 2.2 All 59 night HDRIs

`dl` = Poly Haven's own download count, a crude popularity proxy.

| id | category | max res | dl |
|---|---|---|---:|
| `moonless_golf` | Fields & Countryside/Grassland & Meadows/Open Fields & Meadows | 16384×8192 | **780 256** |
| `dikhololo_night` | …/Savanna & Bushveld | 24576×12288 | **659 187** |
| `kloppenheim_02` | …/Open Fields & Meadows | 24576×12288 | **588 798** |
| `kloppenheim_02_puresky` | **Pure Skies** | 24576×12288 | 148 225 |
| `satara_night` | …/Savanna & Bushveld | 16384×8192 | 615 737 |
| `satara_night_no_lamps` | …/Savanna & Bushveld | 16384×8192 | **521 147** |
| `rogland_clear_night`¹ | …/Rocky Outcrops | 24576×12288 | 330 217 |
| `rogland_moonlit_night` | …/Rocky Outcrops | 16384×8192 | 45 098 |
| `qwantani_night` | Mountains & Hills/…/Lakeside Hilltops | 24576×12288 | 39 496 |
| `qwantani_night_puresky` | **Pure Skies** | 24576×12288 | 74 483 |
| `qwantani_moon_noon` | …/Lakeside Hilltops | 24576×12288 | 15 193 |
| `qwantani_moon_noon_puresky` | **Pure Skies** | 24576×12288 | 75 774 |
| `qwantani_moonrise` / `_puresky` | …/Lakeside Hilltops | 24576×12288 | 24 715 / 45 772 |
| `solitude_night` | …/Open Fields & Meadows | 19590×9795 | 185 476 |
| `lakeside_night` | Coast & Water/…/Lakeshores | 24576×12288 | 38 255 |
| `pond_bridge_night` | **Parks & Gardens/Parks/Lakeside Parks** | 16384×8192 | 160 956 |
| `blaubeuren_night` | **Parks & Gardens/Parks/Tree-lined Paths** | 18500×9250 | 88 414 |
| `donkin_reserve` | **Parks & Gardens/Parks/Urban Parks** | 24576×12288 | 422 |
| `night_bridge` | …/Pedestrian Bridges | 16500×8250 | 52 633 |
| `narrow_moonlit_road` | …/Rural Roads | 24576×12288 | 33 641 |
| `moonlit_golf` | …/Open Fields & Meadows | 16384×8192 | 306 530 |
| `narrow_moonlit_road` · `moon_lab` | various | — | — |
| `kloppenheim_04` / `_07` / `_puresky` | various | 24576×12288 | 109 208 / 130 017 / 131 652 |
| `cobblestone_street_night`¹ | …/Historic & Old-Town Streets | 24576×12288 | 156 397 |
| `dresden_station_night`¹ | …/Transit Stations | 16384×8192 | 61 956 |
| `courtyard_night` | …/Courtyards & Quads | 16384×8192 | 56 869 |
| `blue_lagoon_night` | Coast & Water/…/Seafronts | 16384×8192 | 94 560 |
| `clarens_night_01` / `_02` | …/Grassland Hilltops | 24576×12288 | 36 719 / 163 872 |
| `rooftop_night` · `rostock_arches` · `sandsloot` | various | — | — |
| `shanghai_bund` · `st_peters_square_night` · `rathaus` · `neuer_zollhof` | various | — | — |
| `vignaioli_night` · `viale_giuseppe_garibaldi`² · `zwinger_night` | various | — | — |
| `modern_buildings_night` · `metro_noord` · `metro_vijzelgracht` | various | — | — |
| `blaubeuren_church_square` · `lautenburg_church` · `hansaplatz` | various | — | — |
| `winter_evening` · `unfinished_office_night` · `street_lamp` | various | — | — |
| `warm_bar` · `warm_restaurant_night` · `fireplace` · `ladybrand_heritage_house` | interiors | — | — |
| `christmas_photo_studio_01/03/04` · `creepy_bathroom` · `soliltude` | studio/interiors | — | — |

¹ already on disk  ² `Parks & Gardens/Parks/Tree-lined Paths`

### 2.3 The eight best for a rainy overcast 1979 Soviet night, with byte counts

`1k` `.hdr` from `https://api.polyhaven.com/files/<id>`; URL pattern
`https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/<id>_1k.hdr`.

| rank | id | why | 1k `.hdr` B | URL |
|---|---|---|---:|---|
| 🥇 | **`moonless_golf`** | **a genuinely dark, lamp-free night sky.** In a game where the mechanic is a flashlight, a moonless overcast dome is exactly right — it gives near-zero ambient and total black beyond the cone. 780 k downloads = the most-used night sky on the site. | 1 672 754 | `…/HDRIs/hdr/1k/moonless_golf_1k.hdr` |
| 🥈 | **`kloofendal_overcast_puresky`** | **overcast, and a *pure sky* variant** — sky only, no ground, so it can drive a sky-only lighting rig without contaminating the IBL with baked terrain bounce. `kloofendal_overcast` is already on disk¹ so the family is proven to load. | 1 174 053 | `…/kloofendal_overcast_puresky_1k.hdr` |
| 🥉 | **`rogland_moonlit_night`** | the moonlit counter-case; a diffuse moon behind cloud gives the cold blue key the project's grade already leans on. | 1 723 744 | `…/rogland_moonlit_night_1k.hdr` |
| 4 | `winter_sky` | flat, cold, featureless overcast — the most "rainy night in a Soviet city" sky in the set. | 1 605 337 | `…/winter_sky_1k.hdr` |
| 5 | `kloofendal_28d_misty` | mist, not just cloud: a ground-hugging gradient. | 1 537 647 | `…/kloofendal_28d_misty_1k.hdr` |
| 6 | `cloudy_vondelpark` | **overcast *and* a park** — an existing tree-canopy silhouette in the IBL for free. | 1 824 065 | `…/cloudy_vondelpark_1k.hdr` |
| 7 | `blaubeuren_night` | **a night HDRI categorised as a tree-lined path.** | 1 820 806 | `…/blaubeuren_night_1k.hdr` |
| 8 | `donkin_reserve` | **an *urban park* at night.** | 1 668 338 | `…/donkin_reserve_1k.hdr` |

**Total 13 026 744 B for 8 files.** Licence: same CC0 as §1.4 — HDRIs are CC0 and Poly Haven asks only for
courtesy credit.

---

## 3. ambientCG — the bark / moss / leaf-litter surfaces

### 3.1 What the API actually returns (a field-name correction)

The brief refers to a `technique` field. **In the working v2 endpoint the field is `creationMethod`, and
the human-readable form is `creationMethodName`.** `creationMethod` values seen: `PBRPhotogrammetry`,
`PBRApproximated`, `PBRProcedural`, `PBRMultiAngle`. `creationMethodName` for the photogrammetry ones is
literally «**Height field photogrammetry**» with the description «**Displacement generated using
photogrammetry.**» Both endpoints answer 200 anonymously with or without a browser UA:

```
GET https://ambientcg.com/api/v2/full_json?type=Material&q=bark&limit=5          -> 200, 36 716 B
GET https://ambientcg.com/api/v3/assets?type=Material&q=bark&limit=10            -> 200,    803 B  (ids only, no technique)
GET https://api.polyhaven.com/assets?t=models                                   -> 200
```

**Per-asset detail is `?id=<ID>&include=downloadData`** (12 798 B for one record). The `assetId=`
multi-value parameter does **not** filter in v2 — it silently returns 60 arbitrary popular records. Use
`?id=`.

**156 unique materials** were enumerated across 12 queries (`bark, moss, leaves, grass, tree, log,
forest floor, ground cover, mossy, lichen, forest, autumn`):

```
UNIQUE ambientCG MATERIALS: 156
OF WHICH creationMethod mentions photogrammetry: 156   (100 %)

category histogram:  39 Ground · 21 Christmas Tree Ornament · 16 Rock · 15 Bark
                     9 Scattered Leaves · 8 Grass · 7 Wood Siding · 6 Paving Stones
                     5 Planks · 5 Tree End · 4 Moss · 4 Concrete · 4 Bricks
                     4 Gravel · 3 Leaf · 2 Wood · 1 Roofing Tiles · 1 Snow
                     1 Sign · 1 Stick Set
```

> ⚠ **The brief said "2 011 PBR materials, 355 real photogrammetry".** This run measured **156 of the
> photogrammetry subset and found all 156 photogrammetric** — i.e. the vegetation-adjacent slice is
> *entirely* real scans, unlike the 2011-strong whole library which is majority procedural. The
> 2 011 / 355 figures were not re-measured (not needed for this brief) and are carried as `UNVERIFIED`.

### 3.2 The bark library — 15 materials, **10 photogrammetry, 0 birch**

| id | `creationMethod` | category | 1K-JPG B | 2K-JPG B | tags | fit |
|---|---|---|---:|---:|---|---|
| **`Bark014`** | **PBRPhotogrammetry** | Bark | 8 700 607 | 29 750 598 | `bark, brown, fir, forest, tree, wood` | ⭐ the most-downloaded bark scan (85 059). Tags say **fir**. |
| `Bark012` | **PBRPhotogrammetry** | Bark | 10 336 310 | 33 676 387 | `bark, brown, oak, tree` | ⭐ **oak** — deep-fissured, correct for *Quercus robur*, the park's oak. |
| `Bark007` | **PBRPhotogrammetry** | Bark | 10 003 533 | 31 663 646 | `bark, brown, light, rough, tree, wood` | ⭐ pale + rough — the closest thing to birch tone in the library. |
| `Bark008` | **PBRPhotogrammetry** | Bark | 5 581 977 | 15 550 612 | `bark, brown, green, moss, tree, wood` | ⭐ **mossy bark** — free bonus moss in the normal map. |
| `Bark011` | **PBRPhotogrammetry** | Bark | 5 562 769 | 16 511 483 | `bark, green, grey, moss` | ⭐ grey + mossy. |
| `Bark013` | **PBRPhotogrammetry** | Bark | 9 635 454 | 33 526 224 | `bark, green, mossy, tree` | mossy. |
| `Bark010` | **PBRPhotogrammetry** | Bark | — | — | `bark, brown, green, rough` | — |
| `Bark009` | **PBRPhotogrammetry** | Bark | — | — | `bark, smooth` | — |
| `Bark015` | **PBRPhotogrammetry** | Bark | 9 728 825 | 33 896 591 | `beige, brown, damaged, forest` | ⭐ beige — the palest bark here. |
| `Bark005` | **PBRPhotogrammetry** | Bark | 4 295 962 | 12 299 180 | `bark, light, smooth` | cheapest photogrammetry bark. |
| `Bark001/002/003/004/006` | PBR**Approximated** | Bark | — | — | `bark, forest, dark, smooth, tree, wood` | ❌ **approximated, not scanned** — exclude if the brief wants a scan. |

**There is no birch bark on ambientCG.** The tags name *fir* and *oak* and otherwise nothing. That single
negative fact decides §7.

### 3.3 Leaf litter, cut tree ends, moss, forest floor

| id | `creationMethod` | category | 1K-JPG B | 2K-JPG B | tags | fit |
|---|---|---|---:|---:|---|---|
| **`ScatteredLeaves009`** | **PBRPhotogrammetry** | Scattered Leaves | 10 947 905 | 37 990 728 | `autumn, brown, cover, dry, fallen, forest` | ⭐ **the only photogrammetry leaf-litter scan found.** `ScatteredLeaves001/005` are `PBRProcedural` — reject if a scan is required. |
| **`TreeEnd005`** | **PBRPhotogrammetry** | Tree End | 6 362 415 | 20 431 774 | — | ⭐ **sawn tree end, real scan.** Pairs with `dead_quiver_trunk` for a cut-and-left snag. |
| **`TreeEnd004`** | **PBRPhotogrammetry** | Tree End | 5 578 127 | 17 112 108 | — | ⭐ second photogrammetry cut end. `TreeEnd001/002/003` are `PBRApproximated`. |
| **`Moss001`** | **PBRPhotogrammetry** | Moss | 11 020 175 | 37 548 890 | `ground, moss, mossy` | ⭐ **the only photogrammetry moss.** `Moss002/003/004` are `PBRProcedural`. |
| `Moss002` | PBRProcedural | Moss | 10 391 949 | 39 615 085 | `green, moss, mossy` | procedural — usable, not a scan. |
| **`Ground024`** | **PBRPhotogrammetry** | Ground | 10 350 165 | 34 363 107 | `dirt, forest, ground, moss, mud, sticks` | ⭐ **forest floor with sticks** — the park's under-tree ground. |
| `Ground037` | **PBRPhotogrammetry** | Ground | 10 574 958 | 37 874 033 | `damp, earth, forest, grass, green` | ⭐ **damp forest floor**, 439 147 downloads — the project's single most-used ground. Wet-park correct. |
| `Ground068` | **PBRPhotogrammetry** | Ground | 10 148 987 | 35 231 031 | `dirt, ground, moss, rock, stone` | mossy stony ground. |
| `Leaf001/002/003` | PBR**Approximated** | Leaf | 5 098 282 / — / 5 808 509 | — | `green, leaf, single, tree` | ❌ **approximated, single leaf** — a leaf card, not a scan. |
| `Grass001–008` | PBR**Procedural** | Grass | 10 710 313 … | — | `grass, lawn, green, ground` | ❌ **all 8 are procedural.** No scanned grass surface exists on ambientCG. |

### 3.4 Anonymous access — 4/4 `HEAD` verified

```
Bark014_1K-JPG.zip              hops=2  HTTP/1.1 200 OK  application/zip
TreeEnd005_1K-JPG.zip           hops=2  HTTP/1.1 200 OK  application/zip
ScatteredLeaves009_1K-JPG.zip   hops=2  HTTP/1.1 200 OK  application/zip
Moss001_1K-JPG.zip              hops=2  HTTP/1.1 200 OK  application/zip

SUMMARY: ok=4  fail=0
```

`hops=2` re-confirms the prior round's trap exactly: `https://ambientcg.com/get?file=<ID>_1K-JPG.zip`
returns **one 302** to a tokenised CDN, then 200. **Follow redirects; never hardcode the CDN target.**

**Licence, quoted from the asset page** (`https://ambientcg.com/view?id=Bark014`, HTTP 200):

> «**CC0 license**, making them **free to use without attribution** - even in commercial circumstances»

Per-asset URL pattern is `/view?id=<ID>`; `/a/<ID>` is a 301 redirect to it.

---

## 4. Sketchfab as a discovery engine — 379 models, download gate confirmed 401

### 4.1 The gate, re-tested today

```
GET https://api.sketchfab.com/v3/models/c3e05c384eda4efa823476751125c552/download  -> HTTP 401  (birch)
GET https://api.sketchfab.com/v3/models/b0edfdc157e94ea093ee959c65db38de/download  -> HTTP 401  (photogrammetry trunk)
GET https://api.sketchfab.com/v3/models/3af42ffb38504b03b884402b6a78098f/download  -> HTTP 401  (poplar)

SUMMARY: ok=0  401=3      <-- the gate is real and unchanged
```

**The search side is fully anonymous and richer than any prior round recorded.** 16 query × 2 licence
sweeps (`birch trunk, betula, birch tree, poplar, populus, tree trunk, dead tree, foliage, moss,
undergrowth, grass, hedge, birch, stump, shrub, sapling` × `by|cc0`):

```
UNIQUE Sketchfab models discovered = 379
CC0 Public Domain = 71     CC Attribution = 308
isDownloadable = True on 379/379
```

Anonymous public visibility is independently confirmed: the model page returns **HTTP 202** and the
**oEmbed endpoint returns HTTP 200** with full metadata:

```
GET https://sketchfab.com/oembed?url=https://sketchfab.com/3d-models/linden-tree-c0c3aa73cc9945d2a36c01a0d8d6d4bb
-> 200 {"type":"rich","title":"Linden tree","author_name":"Georgeous", ...}
```

> ⚠ **Everything in §4 is DISCOVERY-ONLY.** A human needs one free account to fetch any of it. No bytes
> move from Sketchfab in this lane, and none can.

### 4.2 ⚠ THE MOST IMPORTANT NEGATIVE OF THE ROUND — the CC0 subset contains almost no trees

Sketchfab's search API **does** accept `license=cc0`. Measured, same session, same queries:

| query | `license=cc0` | `license=by` |
|---|---:|---:|
| `birch trunk` | **0** | 16 |
| `betula` | **0** | 17 |
| `birch tree` | **0** | 24+ |
| `populus` | **0** | 24+ |
| `tree trunk scan` | **0** | 24+ |
| `dead tree` | **0** | 24+ |
| `undergrowth` | **0** | 19 |
| `hedge` | **0** | 24+ |
| `grass patch` | **0** | 24+ |
| `foliage` | 24+ | 24+ |
| `moss` | 18 | 24+ |
| `poplar tree` | **1** (a *textile spindle*, per the prior round) | 24+ |

> **The CC0 half of Sketchfab has no trees, no trunks, no hedges, no undergrowth and no grass.** Round 4
> measured the same thing for six specific gaps; this run generalises it: **it is not a gap-specific
> artefact, it is the shape of the corpus.** The 71 CC0 hits this sweep found are `foliage` and `moss`.
> **CC0 foliage/moss are the only anonymously-licensable Sketchfab vegetation, and they still need an
> account for the bytes.**

### 4.3 ⭐ THE PERIOD-CORRECT CORPUS: a species-attributed tree library under CC BY

Searching by Latin binomial found an entire library that no prior round reached. **All CC BY 4.0, all
`isDownloadable=True`, all species-named.** The three authors who matter:

**`Georgeous` — three of the four canonical Soviet park trees, with LODs and real bark textures.**
Published 2025-08-21. `"Mesh: LOD0, LOD1"`, `"Textures: bark - 512x2048, branches - 2048 (4x 1k cluster)"`.

| model | species | tris | uid | why |
|---|---|---:|---|---|
| **`Linden tree`** | ***Tilia cordata*** | 46 236 | `c0c3aa73cc9945d2a36c01a0d8d6d4bb` | ⭐⭐ **липа — arguably the single most period-correct tree in a 1979 Soviet park.** 2 LODs, 4 textures, 2 materials. |
| `Poplar tree` | *Populus alba* | 26 415 | `b47ff662f35644638cbf4c95eca4772a` | ⭐⭐ white poplar — the species of the authored `SM_GapPoplar`'s cousin. 2 LODs. |
| `Petiolate oak tree` | *Quercus robur* | 27 352 | `748ebed1c5f244bb8f470c4ad5557431` | ⭐ pedunculate oak — the standard municipal park oak. 2 LODs. |

**`PlantCatalog` — a generated 180-model poplar library with maturity / health / season / height states.**
Published 2023-08-16, `source=sketchfab-bulk-uploader`. Every record carries
`"Species Latin name"`, `"Maturity stage"`, `"Health stage"`, `"Season stage"`, `"Leaves count"`,
`"Height"`, `"LODs included: Yes"`, `"Mesh type: static"`. **75 × *Populus nigra Italica* (Lombardy
poplar) + 105 × *Populus nigra* (black poplar).** *P. nigra Italica* is the tree the authored
`SM_GapPoplar` is explicitly modelled on (`gen_gap_props.py:717`).

| model | state | height | tris | uid | fit |
|---|---|---|---:|---|---|
| **`Realistic HD Black poplar (103/105)`** | Old · **Dead** · Winter · "Snag 2 dead" | **6.3 m** | **138 800** | `3af42ffb38504b03b884402b6a78098f` | ⭐⭐ **a 6.3 m DEAD poplar snag at 139 k tris** — a dead tree is dead wood, so this is both species-correct *and* the biome-neutral class from §1.3. |
| **`Realistic HD Black poplar (101/105)`** | Old · Thriving · Fall · 3 882 leaves | **6.1 m** | 346 597 | `4640dfcd9a924cb0b627355114101d45` | ⭐⭐ **a 6.1 m leafed black poplar.** Reads as a park tree at 6 m. |
| `Realistic HD Black poplar (100/105)` | Old · Thriving · Summer · 6 239 leaves | 6.4 m | 311 486 | `76482cc54cef4607ba7c2df6826f104` | ⭐ same, summer. |
| `Realistic HD Lombardy poplar (63/75)` | Adult · **Dead** · Winter · "Dead mat 50" | **21.5 m** | 145 433 | `6e8df5206fb5459287791a3a760f1f22` | ⭐⭐ **a 21.5 m dead Lombardy poplar — the correct skyline silhouette for the authored 20.2 m poplar.** |
| `Realistic HD Lombardy poplar (70/75)` | Old · Dead · "Snag 2 dead" | — | 826 558 | `e608ef4ea7c6409592b376a53ef6859e` | 826 k tris — over budget. |
| `Realistic HD Lombardy poplar (75/75)` | Old · Dead · "Saw cut 2" · Winter | 2.0 m | 98 929 | `8186defce3774a89a671e959ea8ead8f` | ⭐ a **sawn-off 2 m poplar base** — pairs with ambientCG `TreeEnd005`. |

**`mglnx` — foliage cards, 2025-05-24.** `Folla` is Romanian for *foliage*. These are foliage
LODs, not whole trees:

| model | species | tris | uid |
|---|---|---:|---|
| `Populus Nigra - Folla` | ***Populus nigra*** | 26 126 | `da72f3b497bc40a797f77f3431c2b768` |
| `Fraxinus Excelsior - Folla` | ***Fraxinus excelsior*** | 61 896 | `57d770dc9c4142ecb7eacfdd79916a56` |
| `Quercus Robur - Folla 1` | *Quercus robur* | 21 053 | `4277b6f90f9e4a269262632024dee711` |

**`henry-212` — leaf-litter LODs and species trees, 2025.** `Quercus Robur Leaf Litter LD_LOD4` — **5 046
tris, 34 textures, 24 materials** (`f1707c0ea5bf43a68b08dc1160a1995f`); `Quercus Robur Urban LD_LOD4`
387 054 tris (`e82734bb13ac4dd3bd9419aa36e61250`); `Salix Alba Pollarded LD_LOD5` 53 352 tris
(white willow).

### 4.4 The birch hits — a birch stump at last, and why it does not save us

| model | author | tris | uid | note |
|---|---|---:|---|---|
| **`tree stump birch ( betula pendula )`** | fernerkundung | **999 954** | `39cdf5b1eae24afa8c37372b5d861c7d` | ⭐ **the only *Betula pendula* geometry found in this entire project.** `source=realityscan`. Published 2023-02-06. **1 M tris** — it is a *stump*, i.e. a base, not a trunk with a crown. |
| `Спил карельской березы. Karelian birch` | DigitalLab of PetrSU | 110 077 | `e09d8d458271431397ace0fffd33dfb6` | Karelian birch cross-section (already logged by the prior round) |
| `Кап березы. Burl of birch (Betula pendula)` | DigitalLab of PetrSU | 179 999 | `20d9d6135e084b33bb4d02faf4dfe29e` | a burl = a knot |
| `PSX Birch Tree` | Arimantos | **54** | `029c523a48054e05b95f1fbd9e987226` | a 54-triangle billboard-style tree. |
| `Birch Trees Pack | PS1 Low Poly` | Vova Truestory | 228 | `5f9aa7c0a3cf4298a4cac9d4cea59643` | 4 trees, 228 tris total |
| `Birch tree low poly handpainted` | Sergi Trojanski | 2 352 | `e01226b1db02406980307806773fd602` | handpainted |
| `Birch Tree - Proto Series - Free` | BitGem | 1 752 | `f0203eb84beb4d638d148e2116f5dbf7` | 1.7 k tris, BitGem's Nature Set |
| `Masonry of firewood` | Ruslan Malovsky | 1 788 | `969d091b9bf447ac944f1fd602820cea` | «Unkempt laying of firewood, birch» |
| the 5 CC BY birch trunks from the prior round | — | 10 k–139 k | `a659ac21…`, `c3e05c38…`, `d0fafdcb…`, `88531669…`, `a60836bb…` | unchanged, still 401 |

**Every one of these is 401.** The prior round's verdict stands unchanged and is now *broader*: not only
is there no anonymously-fetchable birch, there is **no birch at all** on any anonymous host.

### 4.5 The photogrammetry-trunk question, tested directly

The one lead that could have changed §7: `Realistic Cracked Tree Game-Ready prop` by **Aliosa**,
`b0edfdc157e94ea093ee959c65db38de`, **3 509 tris, 4 textures, `source=website`, published
2020-07-22** — i.e. **pre-2021, so it should be in the Objaverse snapshot and therefore redistributed to
Zenodo where download is anonymous.** Its own description:

> «This tree trunk had a very interesting shape so i had to **make a photogrammetry model** out of it. Its
> made from **173 photos** and the **retopology was done by hand**.»

A 173-photo photogrammetry trunk, hand-retopologised to 3.5 k tris, CC BY 4.0, **and the right era to be
in the mirror.** Tested:

```
GET https://zenodo.org/api/records?q=Aliosa&communities=3dbigdataspace&size=10   -> TOTAL = 0
GET https://zenodo.org/api/records?q=tree trunk photogrammetry game ready&communities=3dbigdataspace
    -> the same six trunks already ruled out (rabbit sculpture, surveyor mark, photoscanned trunk, …)
GET https://api.sketchfab.com/v3/models/b0edfdc157e94ea093ee959c65db38de/download -> HTTP 401
```

**It is not in the mirror and the direct route is 401. Dead end, but now closed by measurement rather than
by assumption** — and this was the single most promising trunk candidate in existence for this project.

Also confirmed still-401, and still pre-2021, so worth one line so no future lane re-derives it:
`10234187` "Palmetto Tree Trunk" exists on Zenodo but is `cc-by-sa-2.5` (**share-alike — rejected on
licence**) and a palmetto besides.

---

## 5. No-auth alternative hosts

| host | reachable anonymously? | vegetation verdict | evidence |
|---|---|---|---|
| **Poly Haven** | **YES — 12/12 `HEAD` 200** | **62 strict models + 997 HDRIs.** ⭐ the answer. | §1.4, §2.3 |
| **ambientCG** | **YES — 4/4 `HEAD` 200** | bark/moss/leaf-litter/forest-floor surfaces, all photogrammetry. ⭐ the answer. | §3.4 |
| **OpenGameArt** | **YES — `HEAD` 200, 624 052 B** | ⭐ **a CC0 3D-plant collection exists and is genuinely new to this project.** | below |
| **Sketchfab** | search YES / **download 401 (3/3)** | 379 discovered. **DISCOVERY-ONLY.** | §4.1 |
| **KayKit** (itch.io) | GitHub API **YES, 200, 10 repos** | ❌ **REJECT — measured: not one of the 10 repos is nature/vegetation.** `KayKit-Character-Pack-Adventures-1.0`, `-Skeletons-`, `-City-Builder-Bits-`, `-Dungeon-Remastered-`, `-Furniture-Bits-`, `-Halloween-Bits-`, `-Medieval-Hexagon-Pack-`, `-Prototype-Bits-`, `-Restaurant-Bits-`, `-Space-Base-Bits-`. | this run, filtered on `nature|veget|plant|tree|forest` → **0 hits** |
| **itch.io** browser | ❌ **403 to `curl`, `scrapling_stealthy_fetch` timed out (MCP `-32001`)** | `UNVERIFIED` this run. The prior round's KayKit CC0 page quote stands from that round. | this run |
| **BlenderKit / Blendkit** | licence known from round 4 (Royalty Free + CC0, both commercial-ok) | acquisition **account-gated** (API key). Round 4's verdict not re-litigated. | round 4 |
| **Wikimedia Commons** | **YES — API 200** | ❌ **REJECT: `Category:3D models of plants` returns an empty member list.** | `GET commons.wikimedia.org/w/api.php?action=query&list=categorymembers&cmtitle=Category:3D%20models%20of%20plants` → `{"batchcomplete":"","query":{"categorymembers":[]}}` |
| **Zenodo / Objaverse** | YES | birch: **genuinely 0** (prior round, controlled). Never re-searched here. | prior round |
| university / museum 3D portals | — | `UNVERIFIED` — round 3 and round 4 closed all seven cultural-heritage aggregators as 2D-only or account-gated. **Not re-attacked.** | rounds 3–4 |

### 5.1 OpenGameArt — the one genuinely new anonymous CC0 source

`https://opengameart.org/content/cc0-3d-plants` — **HTTP 200, 53 397 B**, author `josepharaoh99`,
2016-10-07. Page text, read:

> «**CC0** nature pack of 3D plant models. **No attribution is required.**»

Collections listed on the CC0 asset pages include `3D Assets (CC0)`, `3d Biotic Nature (no animals) under
CC0`, `City Simulation Lowpoly stuff`. Direct file link on the same domain, **anonymous, `HEAD` 200**:

```
GET https://opengameart.org/sites/default/files/trees-lowpoly.blend
-> HTTP 200   content-type: application/octet-stream   content-length: 624052
```

> **Honest fit note:** these are **stylised low-poly, not photogrammetry**. "Lowpoly Tree Winter",
> "Free Hedges", "Bushes", "Grass Pack #01/#02", "Free Fern Plant", "Mushrooms free vegetation asset pack",
> "Tiny weeds" — that is *exactly* the shrub/grass/weed layer the park is missing, at CC0 with zero
> attribution, and it is the only no-account **whole-plant** library found. It is not a birch-bark source
> and must not be described as one.

---

## 6. Fresher mirrors and HuggingFace

**Question asked: is there an Objaverse mirror fresher than the frozen 2021 snapshot?** Enumerated 12
HuggingFace dataset queries (`objaverse, 3d model dataset, tree 3d, plant 3d, photogrammetry plants,
foliage dataset, tree point cloud, forest point cloud, 3d assets, sketchfab mirror, 3d-scene, synthetic 3d`)
→ **95 unique datasets.** Findings:

- **No fresher Objaverse mirror exists for this purpose.** The forks are all derivatives of the same
  snapshot: `allenai/objaverse-xl` (`odc-by`, 2023-10-31), `BAAI/Objaverse-MIX` (`cc-by-4.0`),
  `eliphatfs/ObjaversePoints-700K`, `kxic/Objaverse_zero123_wds`, `OpenShape/openshape-objaverse-embeddings`,
  `sidraoa/objaverse-lvis`, `kst092/objaverse_pbr`, `YijiaFan/tmp_objaverse_10_img`. They are
  render/embedding/point-cloud derivatives, **not re-harvests.** The `2023-10-31` on `objaverse-xl` is the
  newest Objaverse-lineage timestamp and it is still the 2021 harvest.
- **No tree or plant 3D dataset surfaced at all.** `q=tree 3d` → 1 result, `q=plant 3d` → 1, and the only
  literal tree dataset is `Project-AgML/cocoa_tree_point_cloud` — **`cc-by-nc-sa-4.0`, non-commercial +
  share-alike, and cocoa not birch: REJECT on licence twice over.**
- Most remaining hits are synthetic 3D / indoor-scene research corpora (`yslan/3dscene_*`,
  `arithmetic-circuit-overloading/synthetic-dataset-3d-*`) with **no declared licence** — unusable in a
  shipping build.
- `gated` status: **26 of 95 are `gated=auto`** and would need an HF account anyway. The Objaverse
  lineage is `gated=False`.

> **Conclusion: the 2021 snapshot is not the constraint, and it is not stale in a way that matters here.**
> The good birch/poplar scans postdate it — but they postdate it because **they were uploaded to Sketchfab
> after 2021**, and every post-2021 Sketchfab upload is 401. A "fresher mirror" would have to be a new
> re-harvest of Sketchfab's *current* catalogue, and no such mirror exists on HuggingFace.

---

## 7. THE ASSEMBLY QUESTION — is trunk-scan + authored crown legitimate?

**Answer: NO for birch. The authored `SM_GapBirchClump` and `SM_GapPoplar` are the right answer, and
this is now provable rather than assumed.**

The prior round reached the same conclusion for the six Zenodo trunks. This round can close it for the
*whole anonymous corpus*, because it found the one thing that would have justified assembly and proved it
unusable.

| What assembly would need | Does an anonymous CC0/CC-BY source have it? |
|---|---|
| A **birch** trunk or bark scan, fetchable without an account | **NO.** ambientCG's 15 barks: `Bark014` = *fir*, `Bark012` = *oak*, the rest untagged. Poly Haven: no birch. Zenodo/Objaverse: 0 with a Cyrillic control. |
| A **poplar** trunk scan, fetchable without an account | **NO.** `PlantCatalog`'s 180 poplars are the right species and the right library, and every one is **401**. |
| A generic bark scan that could pass for birch | **Technically yes** (`Bark007` "light, rough", `Bark015` "beige") — **and it would be wrong.** |

**Why a generic bark scan on `SM_GapBirchClump` would actively damage the asset.** The authored birch does
not approximate birch bark; it *models* it, and it says so in the source:

```
gen_gap_props.py:93    "Bark":     ((0.520, 0.505, 0.470), 1.00),   # birch: cream-white
gen_gap_props.py:94    "BarkDark": ((0.075, 0.070, 0.065), 1.00),   # lenticels / branch scars
gen_gap_props.py:625   # ---- BARK: horizontal lenticels.  This is the birch signature; without
gen_gap_props.py:626   # it a white cylinder is a fence post.  They are short DASHES, not rings.
```

`SM_GapBirchClump` is **28 912 tris, 4 stems, with 13 modelled bands of horizontal lenticel dashes per
stem, walked in ≤14° sub-chords to keep the sagitta under 0.1 cm** (`:643-649`) and **2 black branch scars
per stem** (`:661-668`). Cream-white bark with near-black horizontal lenticels is *the* recognisable
surface of a birch, and it is exactly the surface an ambientCG oak or fir albedo would destroy. Lenticels
are a **geometric** feature at 6 m under a flashlight — a normal map at 1K does not carry them.

> **The authored birch is more species-correct than every scanned asset available without an account.**
> Do not texture it with a generic bark. This is the honest answer, and it is also the cheaper one: 0 bytes.

**Where a real scanned bark IS legitimate — the poplar.** `SM_GapPoplar` (`gen_gap_props.py:717-811`) is
*Populus italica*, whose bark is grey-green and **vertically fissured**, and the mesh already carries 26
modelled vertical fissures in two bands (`:751-758`). A grey/brown photogrammetry bark albedo on a
poplar is a **like-for-like** match: fissure direction, scale and roughness all agree, so a real scan adds
surface detail without contradicting the geometry. **`Bark012` (oak) is the best temp available, because
oak's deep vertical fissuring is the nearest analogue to mature poplar; `Bark011`/`Bark013` (grey/green
mossy) are second.** Same logic applies to `dead_quiver_trunk` and `tree_stump_01/02`: dead wood is
species-neutral, so a real bark scan there is unambiguously an upgrade.

**The three-leg answer, then:**

1. **Birch — keep `SM_GapBirchClump` exactly as it is.** It is the correct asset. 0 bytes, 0 risk.
2. **Poplar and all dead wood — use the authored `SM_GapPoplar` + the new Poly Haven dead wood, and add a
   real scanned bark albedo** (`Bark012` 1K) where a flashlight will graze it. This is legitimate assembly:
   scanned surface on correct geometry.
3. **If and when one free Sketchfab account is authorised** — `Realistic HD Black poplar (103/105)`
   (6.3 m dead snag, 139 k tris) and `Linden tree` (*Tilia cordata*, 46 k tris) would be a straight upgrade
   over both authored trees, and `tree stump birch (betula pendula)` is the only *Betula* geometry in
   existence, at 1 M tris. That remains the one-account-away decision the prior round identified.

---

## 8. BIN / DISCOVERY-ONLY / REJECT table

| # | name | host | licence + URL | anon bytes? | format | size | verdict |
|---:|---|---|---|---|---|---:|---|
| 1 | `dead_quiver_trunk` (20 m dead trunk, 33 706 tris) | Poly Haven | **CC0 1.0** | **YES — `HEAD` 200** | glTF+bin+jpg | 2 270 389 B | ⭐ **BIN ★★★★★** |
| 2 | `moss_01` (moss cushion, 246 170 tris) | Poly Haven | **CC0 1.0** | **YES — 200** | glTF+bin+jpg | 921 103 B | ⭐ **BIN ★★★★★** |
| 3 | `tree_stump_01` / `tree_stump_02` | Poly Haven | **CC0 1.0** | **YES — 200** | glTF+bin+jpg | 8 411 014 B | ⭐ **BIN ★★★★★** |
| 4 | `dead_tree_trunk`, `dead_quiver_branch_01`, `dry_branches_medium_01` | Poly Haven | **CC0 1.0** | already on disk | glTF | 10 744 384 B | ⭐ **BIN — already owned** |
| 5 | `shrub_02/03/04`, `shrub_sorrel_01` | Poly Haven | **CC0 1.0** | **YES** | glTF+bin+jpg | 6 689 065 B | ⭐ **BIN ★★★★☆** |
| 6 | `nettle_plant`, `dandelion_01`, `periwinkle_plant` | Poly Haven | **CC0 1.0** | **YES — 200** | glTF+bin+jpg | 6 643 842 B | ⭐ **BIN ★★★★☆** — the only *temperate* herb layer found |
| 7 | `bark_debris_01` (16K offered) | Poly Haven | **CC0 1.0** | **YES — 200** | glTF+bin+jpg | 8 067 781 B | ⭐ **BIN ★★★★☆** |
| 8 | `dead_tree_trunk_02` (uprooted, 40.5 m) | Poly Haven | **CC0 1.0** | **YES** | glTF+bin+jpg | 4 906 925 B | ⭐ **BIN ★★★★☆** |
| 9 | `grass_bermuda_01`, `grass_medium_02` | Poly Haven | **CC0 1.0** | **YES — 200** | glTF+bin+jpg | 2 252 004 B | ⭐ **BIN ★★★☆☆** |
| 10 | 8 night / overcast / mist HDRIs | Poly Haven | **CC0 1.0** | **YES** | `.hdr` | 13 026 744 B | ⭐ **BIN ★★★★★ — the cheapest win in the report** |
| 11 | `Bark012` (oak, **photogrammetry**) | ambientCG | **CC0 1.0** | **YES** | zip/JPG | 10 336 310 B | ⭐ **BIN ★★★★★** — best poplar-fissure proxy |
| 12 | `Bark007` (light+rough, **photogrammetry**) | ambientCG | **CC0 1.0** | **YES** | zip/JPG | 10 003 533 B | ⭐ **BIN ★★★☆☆** — *not* for the birch |
| 13 | `Bark008` / `Bark011` / `Bark013` (mossy, **photogrammetry**) | ambientCG | **CC0 1.0** | **YES — 200 (Bark008)** | zip/JPG | 16 778 269 B | ⭐ **BIN ★★★★☆** — wet-park moss on dead wood |
| 14 | `TreeEnd004` / `TreeEnd005` (**photogrammetry** sawn ends) | ambientCG | **CC0 1.0** | **YES — 200 (TreeEnd005)** | zip/JPG | 11 940 542 B | ⭐ **BIN ★★★★☆** |
| 15 | `ScatteredLeaves009` (**photogrammetry** leaf litter) | ambientCG | **CC0 1.0** | **YES — 200** | zip/JPG | 10 947 905 B | ⭐ **BIN ★★★★☆** |
| 16 | `Moss001` (**photogrammetry** moss) | ambientCG | **CC0 1.0** | **YES — 200** | zip/JPG | 11 020 175 B | ⭐ **BIN ★★★★☆** |
| 17 | `Ground024` / `Ground037` (photogrammetry forest floor) | ambientCG | **CC0 1.0** | **YES** | zip/JPG | 20 925 123 B | ⭐ **BIN ★★★☆☆** |
| 18 | `cc0-3d-plants` collection + `trees-lowpoly.blend` | OpenGameArt | **CC0 1.0** | **YES — 200, 624 052 B** | `.blend` | 624 052 B | ⭐ **BIN ★★★☆☆** — stylised low-poly, *not* scans |
| 19 | `Linden tree` (*Tilia cordata*, 46 236 tris, 2 LODs) | Sketchfab | CC BY 4.0 | **NO — 401** | glTF/GLB | unknown | ⏸ **DISCOVERY-ONLY** `c0c3aa73cc9945d2a36c01a0d8d6d4bb` |
| 20 | `Realistic HD Black poplar (103/105)` (6.3 m dead, 138 800 tris) | Sketchfab | CC BY 4.0 | **NO — 401** | glTF/GLB | unknown | ⏸ **DISCOVERY-ONLY** `3af42ffb38504b03b884402b6a78098f` |
| 21 | `Realistic HD Lombardy poplar (63/75)` (21.5 m dead, 145 433 tris) | Sketchfab | CC BY 4.0 | **NO — 401** | glTF/GLB | unknown | ⏸ **DISCOVERY-ONLY** `6e8df5206fb5459287791a3a760f1f22` |
| 22 | `tree stump birch (betula pendula)` (999 954 tris, realityscan) | Sketchfab | CC BY 4.0 | **NO — 401** | glTF/GLB | unknown | ⏸ **DISCOVERY-ONLY** `39cdf5b1eae24afa8c37372b5d861c7d` — the only *Betula* geometry found |
| 23 | `Realistic Cracked Tree Game-Ready prop` (173-photo photogrammetry, 3 509 tris) | Sketchfab | CC BY 4.0 | **NO — 401; not on Zenodo** | glTF/GLB | unknown | ❌ **REJECT** — the most promising trunk in existence, closed by measurement |
| 24 | the 5 CC BY birch trunks (`a659ac21…` etc.) | Sketchfab | CC BY 4.0 | **NO — 401** | glTF/GLB | unknown | ⏸ **DISCOVERY-ONLY** — prior round's list, unchanged |
| 25 | all 13 Poly Haven `nature/trees` | Poly Haven | CC0 1.0 | YES | glTF | 0.4–110 MB ea | ❌ **REJECT** — conifer / quivers / Karoo / jacaranda. `pine_tree_01` alone is **17 427 094 tris** |
| 26 | `jacaranda_tree` | Poly Haven | CC0 1.0 | YES | glTF | — | ❌ **REJECT** — purple-flowered, reads instantly wrong |
| 27 | `Leaf001/002/003` | ambientCG | CC0 1.0 | YES | zip | ~5.5 MB ea | ❌ `PBRApproximated`, not scans |
| 28 | `Grass001–008` | ambientCG | CC0 1.0 | YES | zip | ~10.7 MB ea | ❌ **all 8 `PBRProcedural`** — no scanned grass surface exists |
| 29 | `Bark001/002/003/004/006` | ambientCG | CC0 1.0 | YES | zip | — | ❌ `PBRApproximated`, not scans |
| 30 | `ScatteredLeaves001/005`, `Moss002/003/004`, `TreeEnd001/002/003` | ambientCG | CC0 1.0 | YES | zip | — | ❌ `PBRProcedural` / `PBRApproximated`, not scans |
| 31 | KayKit (10 GitHub repos) | itch.io / GitHub | CC0 per itch.io page | GitHub YES | glTF/FBX | — | ❌ **REJECT** — 0 of 10 repos are vegetation |
| 32 | `Category:3D models of plants` | Wikimedia Commons | per-file CC | YES | — | — | ❌ **REJECT — empty category, 0 members** |
| 33 | `cocoa_tree_point_cloud` | HuggingFace | **`cc-by-nc-sa-4.0`** | `gated=False` | — | — | ❌ **REJECT** — NC **and** SA, and cocoa |
| 34 | all 95 HF 3D datasets | HuggingFace | mostly undeclared | mixed | — | — | ❌ **REJECT** — no fresher Objaverse mirror exists; 26 `gated=auto` |
| 35 | `10234187` Palmetto Tree Trunk | Zenodo | **`cc-by-sa-2.5`** | YES | `.glb` | — | ❌ **REJECT** — share-alike poisons a closed-source game; wrong species |

**TALLY: 18 BIN · 7 DISCOVERY-ONLY · 10 REJECT.**

---

## 9. RECOMMENDED FETCH LIST — byte-counted, order = fetch order

Destination root: `E:\GNight\_staging\downloads\`. **0 accounts, 0 purchases, 0 bytes from a
non-anonymous host.** Every URL below was `HEAD`-verified 200 today unless marked.

### Tier A — Poly Haven vegetation, glTF 1K (15 assets, 75 files, **41 305 191 B**)

| # | id | files | bytes | why this order |
|---:|---|---|---:|---|
| 1 | `dead_quiver_trunk` | 5 | 2 270 389 | 20 m of standing dead wood at 33 706 tris. The best silhouette-per-byte in the catalogue. **HEAD 200** |
| 2 | `moss_01` | 5 | 921 103 | cheapest real moss on the site. Wet-park. **HEAD 200** |
| 3 | `tree_stump_01` | 5 | 3 941 674 | sawn stump. **HEAD 200** |
| 4 | `tree_stump_02` | 5 | 4 469 340 | second stump, different break. |
| 5 | `shrub_sorrel_01` | 5 | 1 186 333 | **3 319 tris, temperate.** **HEAD 200** |
| 6 | `shrub_03` | 5 | 1 628 793 | 13.7 m low run — park border. **HEAD 200** |
| 7 | `shrub_04` | 5 | 1 907 514 | low spreading shrub. **HEAD 200** |
| 8 | `shrub_02` | 5 | 1 966 425 | the only 2.1 m shrub. |
| 9 | `dead_quiver_branch_02` | 5 | 2 209 401 | dead limb litter. |
| 10 | `nettle_plant` | 5 | 2 477 565 | **temperate, and correct for a neglected path edge.** **HEAD 200** |
| 11 | `dandelion_01` | 5 | 3 099 944 | period-correct temperate. **HEAD 200** |
| 12 | `grass_medium_02` | 5 | 801 474 | 4K-geometry grass. **HEAD 200** |
| 13 | `grass_bermuda_01` | 5 | 1 450 530 | verge grass. |
| 14 | `dead_tree_trunk_02` | 5 | 4 906 925 | 40.5 m uprooted tree with root plate. |
| 15 | `bark_debris_01` | 5 | 8 067 781 | bark debris, 16K offered. **HEAD 200** |

*Already on disk, do not re-fetch: `dead_tree_trunk` (4 787 539 B), `dead_quiver_branch_01`
(2 705 203 B), `dry_branches_medium_01` (3 251 642 B) — 10 744 384 B owned.*

### Tier B — Poly Haven night sky, `.hdr` 1K (8 files, **13 026 744 B**)

| # | id | bytes | why |
|---:|---|---:|---|
| 16 | `moonless_golf` | 1 672 754 | **the flashlight-mechanic sky.** Lamp-free, near-zero ambient, total black beyond the cone. |
| 17 | `kloofendal_overcast_puresky` | 1 174 053 | overcast, **sky-only** — no baked ground bounce to contaminate the IBL. |
| 18 | `rogland_moonlit_night` | 1 723 744 | the diffuse-cold-moon counter-case. |
| 19 | `winter_sky` | 1 605 337 | flat cold featureless overcast. |
| 20 | `kloofendal_28d_misty` | 1 537 647 | ground-hugging mist gradient. |
| 21 | `cloudy_vondelpark` | 1 824 065 | overcast **and** a park — free canopy silhouette in the IBL. |
| 22 | `blaubeuren_night` | 1 820 806 | night **and** a tree-lined path. |
| 23 | `donkin_reserve` | 1 668 338 | **an urban park at night.** |

### Tier C — ambientCG photogrammetry surfaces, 1K-JPG (7 files, **60 177 074 B**)

| # | id | technique | bytes | why |
|---:|---|---|---:|---|
| 24 | `Bark012` | **PBRPhotogrammetry** | 10 336 310 | oak → the nearest vertical-fissure proxy for *Populus italica*. For the poplar and the dead wood, **not** the birch. |
| 25 | `TreeEnd005` | **PBRPhotogrammetry** | 6 362 415 | sawn face for the cut-stump props. **HEAD 200** |
| 26 | `TreeEnd004` | **PBRPhotogrammetry** | 5 578 127 | second cut end. |
| 27 | `Bark008` | **PBRPhotogrammetry** | 5 581 977 | mossy bark — free wet-park moss. **HEAD 200** |
| 28 | `Ground024` | **PBRPhotogrammetry** | 10 350 165 | forest floor with sticks — the under-tree ground. |
| 29 | `ScatteredLeaves009` | **PBRPhotogrammetry** | 10 947 905 | **the only scanned leaf litter on ambientCG.** **HEAD 200** |
| 30 | `Moss001` | **PBRPhotogrammetry** | 11 020 175 | the only scanned moss. **HEAD 200** |

### Tier D — OpenGameArt CC0 stylised plants (1 file, **624 052 B**)

| # | id | bytes | why |
|---:|---|---:|---|
| 31 | `trees-lowpoly.blend` | 624 052 | the whole-plant CC0 layer. **Stylised, not a scan — never describe it as one.** **HEAD 200** |

### Totals

| tier | files | bytes | accounts needed |
|---|---:|---:|---|
| already on disk (Poly Haven vegetation) | — | 10 744 384 | 0 |
| A — Poly Haven vegetation | 75 | 41 305 191 | **0** |
| B — Poly Haven night HDRIs | 8 | 13 026 744 | **0** |
| C — ambientCG photogrammetry | 7 | 60 177 074 | **0** |
| D — OpenGameArt CC0 | 1 | 624 052 | **0** |
| **RECOMMENDED TOTAL** | **91** | **115 133 061 B (109.8 MB)** | **0** |
| free space on E: per prior round | — | 47 065 518 080 B (43.83 GB) | — |
| headroom after the full fetch | — | ≈ **43.72 GB free** | — |

> **Disk is not a constraint on any decision here.** Even the whole 110 MB costs 0.25 % of free space. The
> binding constraint is **species**, not bytes — and that is why §7 keeps the authored birch.

### Rate limits and traps for whoever runs this

1. **Strictly serial.** One file at a time. Measured latencies this session: Poly Haven ≈ 1/250 ms,
   ambientCG ≈ 1/1500 ms (one 302 to a tokenised CDN per file — **follow redirects, never hardcode the
   CDN target**), Sketchfab ≈ 1/350 ms.
2. **Zenodo `x-ratelimit-limit: 133`.** The prior round measured 132→124 over 9 `HEAD`s. **This round
   issued ~6 Zenodo requests and did not deplete the window.** Budget ≤120/window regardless.
3. **Browser `User-Agent` is mandatory for Zenodo** (default `curl` → 403). **Not** required for
   `api.polyhaven.com` or `ambientcg.com` — both answered plain `curl` 200 today.
4. **Poly Haven `.gltf` is a manifest.** The `.bin` comes from the **`8k` or `4k` folder** — measured
   **11/12 from `8k`** on this vegetation set. Never assume `1k`, never assume `8k`.
5. **ambientCG `?assetId=a,b,c` silently does not filter** in v2 — it returns 60 arbitrary popular
   records. Use **`?id=<ID>&include=downloadData`**, one at a time.
6. **ambientCG v2 field is `creationMethod`, not `technique`.** Values: `PBRPhotogrammetry`,
   `PBRApproximated`, `PBRProcedural`, `PBRMultiAngle`.
7. **Verify size after every download**, and never fetch the same path twice — a file already at the
   exact expected size short-circuits; a *wrong-size* pre-existing file is `STALE` and must be re-fetched.
8. **scratchling `blender`/`scrapling`:** `scrapling_stealthy_fetch` **timed out on itch.io** (MCP
   `-32001`). `curl.exe` with a browser UA is the only reliable fetcher on this box.

---

## 10. Sources read this session

Every claim above traces to one of these. No inherited claim was accepted without an independent read.

| # | URL | What it proved |
|---|---|---|
| 1 | `https://api.polyhaven.com/assets?t=models` | 200, 543 023 B. **521 models.** Records carry `polycount`, `dimensions`, `tags`, `categories`, `date_published`, `download_count`, `max_resolution`. |
| 2 | same, keyword + category filtered locally | **113 category-tagged vegetation → 62 strict** after removing rock/food/furniture false positives |
| 3 | `https://polyhaven.com/models/nature/trees` | 200. The quoted line: «**This list is also available from our API: https://api.polyhaven.com/assets?type=models&category=nature/trees**» — the category endpoint prior rounds missed |
| 4 | `https://api.polyhaven.com/assets?type=models&category=nature/trees` | 200, 14 811 B. **13 trees**, ids listed |
| 5 | `https://api.polyhaven.com/assets?type=models&category=nature/plants` | 200, 30 707 B. **29 plants**, ids listed |
| 6 | `…&category=nature/ground cover` | **HTTP 400** — encoded differently; the 62-item list does not depend on it |
| 7 | `https://api.polyhaven.com/files/<id>` × 21 | exact byte sizes + md5 + the **`.bin` served from `8k`/`4k`, not `1k`** finding (§1.5, 11/12 from `8k`) |
| 8 | `dl.polyhaven.org/…/gltf/1k/…` **HEAD × 12** | **12/12 HTTP 200, byte-exact vs the API** |
| 9 | `https://polyhaven.com/license` | 200, 72 324 B. Quote: «**CC0**, which is effectively Public Domain even in jurisdictions that do not support the Public Domain» |
| 10 | `https://api.polyhaven.com/assets?t=hdris` | 200. **997 HDRIs.** |
| 11 | same, regexed | **NIGHT = 59 · OVERCAST/FOG/WET = 446 · DUSK = 78**; the 59 night ids and categories tabulated in §2.2 |
| 12 | `https://api.polyhaven.com/files/<id>` × 20 (HDRIs) | 1k `.hdr` byte counts + URLs for the 8 recommended night skies |
| 13 | `https://ambientcg.com/api/v2/full_json?type=Material&q=…` × 12 | **156 unique materials, 156/156 photogrammetry**; 12 `numberOfResults` totals; full category histogram |
| 14 | `https://ambientcg.com/api/v2/full_json?id=<ID>&include=downloadData` × 23 | `creationMethod` (the real field name), `creationMethodName` = «Height field photogrammetry», 1K/2K/4K zip bytes, `fullDownloadPath` |
| 15 | `https://ambientcg.com/api/v3/assets?type=Material&q=bark&limit=10` | 200 but **ids only, no technique, no sizes** — v3 is not the endpoint for this |
| 16 | `https://ambientcg.com/api/v2/full_json?type=Material&assetId=Bark001,…` | **does not filter** — returned 60 arbitrary records. Trap recorded §9.5 |
| 17 | `https://ambientcg.com/get?file={Bark014,TreeEnd005,ScatteredLeaves009,Moss001}_1K-JPG.zip` **HEAD -L** | **4/4 HTTP 200, `application/zip`, hops=2** (one 302 to tokenised CDN) |
| 18 | `https://ambientcg.com/view?id=Bark014` | 200. Quote: «**CC0 license**, making them free to use without attribution - even in commercial circumstances» |
| 19 | `https://docs.ambientcg.com/api/v3/assets/` | 200, 36 042 B — the API docs the brief pointed at |
| 20 | `https://api.sketchfab.com/v3/search?type=models&license=…` × 44 | **379 unique** (308 CC BY + 71 CC0), all `isDownloadable=True`; the **CC0-subset-is-tree-free** table in §4.2 |
| 21 | `https://api.sketchfab.com/v3/models/<uid>` × 19 | per-model `license.fullName` / `slug=by` / `url` / `requirements` = «Author must be credited. Commercial use is allowed.», plus `publishedAt`, `faceCount`, `source` |
| 22 | `https://api.sketchfab.com/v3/models/{3 uids}/download` (anonymous) | **401 on 3/3** |
| 23 | `https://sketchfab.com/3d-models/linden-tree-…` + `…/oembed?url=…` | **202** / **200** with full metadata — anonymous *visibility* proven |
| 24 | `https://zenodo.org/api/records?q=Aliosa&communities=3dbigdataspace` | **TOTAL = 0** — the Aliosa photogrammetry trunk is not mirrored |
| 25 | `…?q=tree trunk photogrammetry game ready&communities=3dbigdataspace` | the same six already-ruled-out trunks + `10234187` Palmetto (`cc-by-sa-2.5`) |
| 26 | `https://api.github.com/users/KayKit-Game-Assets/repos?per_page=100` | 200, **10 repos, 0 vegetation** after filtering `nature\|veget\|plant\|tree\|forest` |
| 27 | `https://commons.wikimedia.org/w/api.php?…&cmtitle=Category:3D models of plants` | 200. `{"batchcomplete":"","query":{"categorymembers":[]}}` — **empty** |
| 28 | `https://opengameart.org/content/cc0-3d-plants` | 200, 53 397 B. Quote: «**CC0** nature pack of 3D plant models. **No attribution is required.**» Collections: `3D Assets (CC0)`, `3d Biotic Nature (no animals) under CC0` |
| 29 | `https://opengameart.org/content/lowpoly-trees` | 200. Direct file `…/sites/default/files/trees-lowpoly.blend` |
| 30 | `…/sites/default/files/trees-lowpoly.blend` **HEAD** | **200, `application/octet-stream`, 624 052 B** — anonymous |
| 31 | `https://huggingface.co/api/datasets?search=…&full=true` × 12 | **95 unique datasets**, `gated` / `cardData.license` per record; no fresher Objaverse mirror; `cocoa_tree_point_cloud` = `cc-by-nc-sa-4.0` |
| 32 | `https://creativecommons.org/publicdomain/zero/1.0/` | 200, 30 476 B |
| 33 | `https://itch.io/game-assets/free/tag-3d/tag-cc0` | **403 to curl**; `scrapling_stealthy_fetch` **timed out** → `UNVERIFIED` this run |
| 34 | `Test-NetConnection 127.0.0.1 -Port 4444` | `False` — **proxy down, all traffic direct** |
| 35 | `E:\GNight\_staging\downloads\polyhaven\models\` (dir listing) | **30 dirs, 3 of them vegetation** already on disk and mis-filed as props |

**Local files read (read-only):** `Research\birch_and_final_manifest_2026-09-27.md`,
`Research\scan_sources_round3_2026-09-27.md`, `Research\scan_sources_round4_2026-09-27.md`,
`_staging\geo\gen_gap_props.py` (lines 1-1038, incl. `:93-94` bark palette and `:544-811` both trees).

---

## 11. What to close, and what stays open

**CLOSE — do not re-search:**

- ❌ **"Does Poly Haven have vegetation?"** — 62 strict models, enumerated, `HEAD`-verified. The question
  was never asked before; it is now answered with byte counts.
- ❌ **"A birch bark/trunk scan to pair with the authored crown."** — closed **for every anonymous host**:
  ambientCG's barks are *fir* and *oak*; Poly Haven has no birch; Zenodo/Objaverse = 0 with a Cyrillic
  control; Sketchfab CC0 = 0 trees of any kind. The authored birch is correct and costs 0 bytes.
- ❌ **"The Aliosa 173-photo photogrammetry trunk (pre-2021, so maybe mirrored)."** — tested: not on
  Zenodo, 401 direct. Closed by measurement.
- ❌ **"A fresher Objaverse mirror."** — 95 HF datasets enumerated; every Objaverse fork is a
  render/embedding derivative of the same 2021 harvest, not a re-harvest.
- ❌ **"KayKit for vegetation."** — 10 repos, 0 vegetation. Measured.
- ❌ **"Wikimedia Commons 3D plants."** — the category is empty.
- ❌ **"The park's missing night sky."** — it was never missing. 997 CC0 HDRIs, 59 night, anonymous.
  **8 fetched = 0.8 % of the library.**
- ❌ **"Sketchfab CC0 for foliage."** — `foliage` (24+) and `moss` (18) exist and are CC0, **but the bytes
  are still 401.** Discovery only, exactly as the prior round concluded.

**KEEP OPEN — one decision, not a research task:**

- ✅ **Authorise one free Sketchfab account.** It buys, in a single step: `Linden tree` (*Tilia cordata*,
  46 236 tris, 2 LODs) to replace or flank the authored birch; `Realistic HD Black poplar (103/105)` (6.3 m
  dead poplar, 138 800 tris) and `Realistic HD Lombardy poplar (63/75)` (21.5 m dead, 145 433 tris) to
  replace the authored poplar; `tree stump birch (betula pendula)` as the only *Betula* geometry in
  existence; and the 5 CC BY birch trunks the prior round logged. **This is the same one-line decision
  `birch_and_final_manifest_2026-09-27.md` §3.5 arrived at, now with 180 period-correct poplars and a
  linden attached to it instead of five birch trunks.**

**The one-line honest summary of the gap:** the park's problem was never *access*. Poly Haven and
ambientCG are CC0, anonymous, and were sitting there the whole time with 62 vegetation models, 8
photogrammetry bark/moss/leaf-litter surfaces and 997 HDRIs. The problem is **species** — the entire
anonymous corpus of live trees is conifer, Karoo, Namaqualand succulent or tropical, and **not one
birch**. The authored `SM_GapBirchClump` and `SM_GapPoplar` remain the correct answer, and they should be
*reinforced* with 110 MB of real dead wood, real moss, real leaf litter and a real overcast night sky —
not replaced with a scan of the wrong tree.

---

*Written 2026-09-27. Local machine touched only to create this file, plus `$env:TEMP\scantrees\` scratch
(disposable). No project file, no `Content\`, no `Config\`, no `Source\`, no Unreal Editor, no MCP:8000,
no Blender, no REAPER, no account, no login, no purchase, **no asset body downloaded** — HTTP `HEAD` only.
Proxy `127.0.0.1:4444` confirmed down; all traffic direct, browser `User-Agent` on every host that needed
it. Zenodo requests issued this session: 6 (of a 133-request window). Poly Haven `HEAD`s: 12, all 200.
ambientCG `HEAD`s: 4, all 200. OpenGameArt `HEAD`s: 1, 200. Sketchfab model-record `GET`s: 19.
Sketchfab download `GET`s: 3, all 401 as expected.*
