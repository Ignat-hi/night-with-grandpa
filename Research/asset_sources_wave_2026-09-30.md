# ASSET SOURCES — supply-lane shortlist for the four level lanes

**Author:** supply lane, 2026-09-30 · **Scope:** licence + retrieval clearance for props, scenery, foliage
**For:** the four `L_*Night` / `L_HomeDawn` placement lanes
**Companion (do not re-derive):** `ASSET_LICENSING_DECISION.md` (2026-09-25, Fab/EULA/audio/fonts),
`WAVE_BRIEF_2026-09-30.md` §3 (engine traps), §5 (zero purchases).

**Method.** Every licence sentence below was read off the source's own licence page **in this
session**. Every retrieval claim is a `HEAD` + ranged `GET` I ran, with the HTTP status and — where
useful — the **magic bytes of the first bytes returned**, so a lane can confirm it got a real file
and not an HTML error page. **Nothing was downloaded into `Content/`.** One ZIP was fetched to
`%TEMP%\opencode\` to list its entries, then deleted.

**Counts in this document were measured this session, not inherited.** Where a prior document's
number was re-measured, both are given.

---

## 1. VERDICT SUMMARY

| Source | Licence | Verbatim proof | Anonymous download? | Geometry? |
|---|---|---|---|---|
| **Poly Haven** | **CC0** ✅ best in class | *"Our assets are all licensed as CC0, which is effectively Public Domain"* / *"You can use our assets for any purpose, including commercial work."* / *"You do not need to give credit or attribution"* / *"…or even in a product you sell."* — `polyhaven.com/license` | **YES**, no interstitial, no account | **YES — 521 models** |
| **Poly Pizza** | **CC0 per model** (labelled on each model page) | model page badge: *"Public Domain (CC0)"* | **YES** — ZIP is anonymous. ⚠ the **API is 401** | **YES** — FBX inside ZIP |
| **ambientCG** | **CC0** ✅ | *"All ambientCG assets are provided under the Creative Commons CC0 1.0 Universal License."* / *"You can copy, modify, distribute and perform the assets, even for commercial purposes, all without asking permission."* / *"You can include the raw files in your project, for example a video game."* — `docs.ambientcg.com/license/` | **YES** | ❌ **34 models, all food.** Textures only |
| **Kenney** | **CC0** ✅ | *"all game assets on the asset pages are public domain licensed (CC0). You're free to use them, even in commercial projects."* / *"Attribution is not required"* — `kenney.nl/support` | **YES** (one click-through) | **YES, ~65 3D packs** — but see the style warning |
| **OpenGameArt** | **per-asset, varies** | per-asset licence field on each content page; e.g. `opengameart.org/content/birch-tree` → `License(s): CC0` | **YES** for files; login only to comment | ⚠ mostly **`.blend` only** |
| **Quaternius** | ⚠ **QAL v1.0 — NOT CC0** | *"You can use these assets, free of charge, in personal, educational, and commercial games… with no credit required. You just can't resell or redistribute the assets themselves as assets."* — `quaternius.com/license` | `drive.google.com` folder + itch.io — **UNVERIFIED** | YES, low-poly |
| **Sketchfab** | n/a | n/a | ❌ **download endpoint returns HTTP 401.** Browse API is 200 — that is *not* permission to download | YES |

### Re-measured counts (2026-09-30, live)

| Library | This session | Prior doc (2026-09-25) | Verdict |
|---|---|---|---|
| Poly Haven models | **521** | not measured | ⛔ the prior doc never measured this |
| Poly Haven HDRIs | **997** | — | — |
| Poly Haven textures | **863** | — | — |
| ambientCG Materials | **2 013** | 2 011 | ✅ consistent (+2 in 5 days) |
| ambientCG 3D-models | **34** | 34 | ✅ **independently confirmed — all 33 food + `3DTreeStump001`** |
| ambientCG HDRIs | **429** | 429 | ✅ consistent |
| Kenney 3D packs | **~65** (4 catalogue pages) | not measured | — |

---

## 2. ⭐ THE HEADLINE: Poly Haven is a GEOMETRY library, and that changes the sourcing plan

**Every prior document in this project treated ambientCG as "the CC0 backstop" and concluded that
CC0 geometry does not exist — that stairs, catwalks, foliage, the building shell and every hero prop
were "Fab-only or hand-modelled" (`ASSET_LICENSING_DECISION.md` §6.6: *"The pivot is viable for
MATERIALS and impossible for GEOMETRY"*).**

**That conclusion was drawn from the wrong library.** Poly Haven is CC0, has no login, and ships
**521 scanned/sculpted 3D models** with categories `industrial`, `lighting`, `furniture`, `shelves`,
`containers`, `structures`, `props`, `electronics`. The full industrial set is a curated,
named collection: **`project_lighthouse` = 112 models**, **`hidden_alley` = 39 models**.

**ambientCG genuinely cannot do geometry** — 34 models, 33 of them food, confirmed by enumeration
this session. That finding stands. It is simply not the only CC0 library.

### 2.1 Poly Haven FBX URL is CONSTRUCTIBLE — no web scraping needed

```
https://dl.polyhaven.org/file/ph-assets/Models/fbx/{res}/{id}/{id}_{res}.fbx
```
`res` ∈ `1k`, `2k`, `4k`, `8k`. Verified working this session at 1k and 2k for
`street_lamp_01`, `modular_factory_facade`, `vintage_radio_transceiver`, `pot_enamel_01`,
`Barrel_01`.

> ⚠ **`{id}` is CASE-SENSITIVE.** Measured: `barrel_01` → **404**, `Barrel_01` → **200**,
> `BARREL_01` → **404**. A wrong-case id is indistinguishable from "asset does not exist".
> **Always copy the id verbatim out of the API.** 34 ids are mixed-case: `ArmChair_01`,
> `Barrel_01`, `Barrel_02`, `Camera_01`, `CashRegister_01`, `Chandelier_01/002/003`,
> `CheeseBox_01`, `CoffeeTable_01`, `Drill_01`, `GothicBed_01`, `Lantern_01`, `Ottoman_01`,
> `SchoolChair_01`, `SchoolDesk_01`, `Shelf_01`, `Sofa_01`, `Television_01`, `WoodenChair_01`,
> `WoodenTable_01/002/003`, `BarberShopChair_01`, `ClassicConsole_01`, `Megaphone_01`,
> `Ukulele_01`, `WetFloorSign_01`, `Rockingchair_01`, `GreenChair_01`, `ClassicNightstand_01`,
> `CoffeeCart_01`, `GothicCabinet_01`, `GothicCommode_01`.

**Poly Haven has no OBJ** (measured 404 on the OBJ path). **FBX is the only format the UE importer
accepts** — convenient, since the brief already restricts import to `.fbx`/`.obj`.

### 2.2 ⭐ You can predict the final UE size WITHOUT downloading

`https://api.polyhaven.com/info/{id}` returns a **`dimensions` array in CENTIMETRES** — the real-world
bounding box. **This is the single most useful fact in this document**, because it settles the scale
trap *before* a byte is downloaded.

**Unit proof, not an assumption:** `Barrel_01` reports `880`. The brief's own reference object is a
200 L drum at **88 cm** real height. Ratio check on an independent prop: `street_lamp_01` = `3 871`
→ 3.87 m street lamp ✅. `painted_wooden_bench` = `889` → 0.89 m bench ✅. `fir_tree_01` = `19 268`
→ 19.3 m conifer ✅. `wheelchair_01` = `1 104` → 1.10 m ✅.

Combine with the brief's measured rule — **import scale is 1.0, never 100** — and the cm value in
this document *is* the number you will measure in UE after import. The `dimensions` and `polycount`
columns below are therefore both a sizing plan and a performance plan.

**Other API fields worth using:** `categories`, `tags`, `polycount`, `texel_density`, `authors`
(provenance — credit the human even though CC0 doesn't require it), `max_resolution`.
`https://api.polyhaven.com/files/{id}` gives per-map URLs and byte sizes (Diffuse is `.jpg`;
Metal / Roughness / Normals are **`.exr`**, and there is both `nor_gl` and `nor_dx`).

### 2.3 ⚠ Poly Haven's ToS bans scraping — but sanctions the API

`polyhaven.com/license` §3.2: *"Web scraping or data mining without express permission"* is
prohibited. §5: *"The use of the public API hosted at api.polyhaven.com is governed by separate API
Terms."*

**So: use `api.polyhaven.com` and `dl.polyhaven.org` freely — that is explicitly permitted. Do not
crawl the website's HTML.** Four agents hammering the HTML pages is what the ToS prohibits; four
agents calling the API is what the ToS blesses. `dl.polyhaven.org` is the CDN the API hands out and
carries no such restriction.

---

## 3. 🌳 THE BIRCH IS SOLVED — retrieval was never actually blocked

`AGENTS.md` and `docs/topic/licensing-and-provenance.md` both record birch as **"closed on existence
and licence, blocked on retrieval (Sketchfab `HTTP 401`)"**. That diagnosis was correct about
Sketchfab and **wrong about the conclusion** — it generalised from one site to all of them.

**Sketchfab's gate re-measured this session, precisely:**
- `api.sketchfab.com/v3/search?…&downloadable=true` → **200** (browsing is public)
- `api.sketchfab.com/v3/models/{uid}/download` → **HTTP 401** ✅ the brief's claim is exactly right

**But Poly Pizza serves birches anonymously.** The page's own metadata, verbatim:
> *"Download Low poly Birch Tree models for free. **No login required.** Optimised for Unity, Unreal and Godot"*

Proof of retrieval: `HEAD` → **200, 98 204 B**; ranged `GET` → **206**, first bytes
`67 6c 54 46 02 00 00 00` = **`glTF`**.

⚠ **The direct `.glb` is useless to this project** — the UE importer rejects glTF. **But the `.zip`
of the same UUID contains an FBX.** Measured by downloading to `%TEMP%` and listing entries:
```
https://static.poly.pizza/f51ba6c2-51e9-43ce-b2a9-ccb0230b55e6.zip   → 39 608 B
  └── BirchTree_1.fbx      raw = 52 332 B
        header: 4b 61 79 64 61 72 61 20 46 42 58 20 42 69 6e 61 72 79  = "Kaydara FBX Binary"
        version = 7400  (FBX 2014/2015 binary)
```

**So the birch pipeline is: model page → read the `<uuid>.zip` URL → unzip → `BirchTree_1.fbx` → import.**

| Birch asset | URL | Note |
|---|---|---|
| Birch Tree (Quaternius) | `https://poly.pizza/m/k6cozoNfLH` | **verified end-to-end this session.** Leafy. `#Plant #Green` |
| Birch Trees (Quaternius) | `https://poly.pizza/m/R7qMWzb7nk` | suggested "Birch Trees" |
| Birch Tree Dead (Quaternius) | `https://poly.pizza/m/RieYOsjDj8` | ⭐ **dead birch — the right choice for a horror park** |
| Birch Tree with Snow (Quaternius) | `https://poly.pizza/m/R4NgnzZHcK` | wrong season for 1979 autumn |
| Birch Tree Dead Snow (Quaternius) | `https://poly.pizza/m/kTL2WYKIPh` | seasonal mismatch |
| Birch Tree (Poly by Google) | `https://poly.pizza/m/b0BZj34bN-K` | Google Poly archive |
| Birch Tree (NicolasBrueckner) | `https://poly.pizza/m/5vv8rSYAv1` | — |

**Retrieval pattern:** on the model page, the GLB appears as
`//static.poly.pizza/<uuid>.glb` in the HTML. **Replace `.glb` with `.zip` and it resolves (200).**
Guessing the filename from the short model id does **not** work — `403` on all of
`{shortid}.glb/.fbx/.obj/.blend`, because the real object key is a full UUID.

⚠ **Poly Pizza's API is 401 anonymously** (`api.poly.pizza/v1.1/search/birch` → `401 (Unauthorized)`).
**Use the website, not the API.** A "Login" link in the page header is navigation, not the gate.

⚠ **Licence-label conflict, recorded honestly:** Poly Pizza badges this model *"Public Domain (CC0)"*,
but Quaternius's own site states **QAL v1.0**, which is *not* CC0. **The stricter of the two
governs — treat it as QAL, not CC0.** Our use (ship inside a game, no standalone redistribution, no
credit required) is permitted under **both**, so the conflict does not block insertion. Do not record
it in the provenance log as CC0.

**Fallback:** `opengameart.org/content/birch-tree` — measured `License(s): CC0`,
`treebirch.blend 562.7 Kb`, `89 download(s)`, page HTTP 200, **login only to post comments**.
⚠ **`.blend` only** — it needs a Blender FBX export before UE will take it.

---

## 4. PER-LEVEL SHORTLISTS

All Poly Haven FBX URLs below are `https://dl.polyhaven.org/file/ph-assets/Models/fbx/1k/{id}/{id}_1k.fbx`
unless the row says otherwise (they are written out in full in the tables).
**Licence for every Poly Haven row: CC0**, proof at `polyhaven.com/license` quoted in §1 — not
repeated per row. **Size column = API `dimensions`, in cm = expected UE size at import scale 1.0.**

### 4.1 `L_ParkNight` — Soviet municipal park, 1979, rain-soaked

| Asset | Exact URL / id | Format | Size (cm, W×D×H) | Tris | Notes / trap |
|---|---|---|---|---|---|
| **Birch Tree Dead** ⭐ | `https://poly.pizza/m/RieYOsjDj8` | FBX in ZIP | measure on import | low | dead = the horror register. QAL not CC0 |
| Birch Tree (leafy) | `https://poly.pizza/m/k6cozoNfLH` | FBX in ZIP | verified 52 332 B | low | `BirchTree_1.fbx`, FBX 7400 |
| Street lamp 01 | `https://dl.polyhaven.org/file/ph-assets/Models/fbx/1k/street_lamp_01/street_lamp_01_1k.fbx` | FBX | 704 × 386 × **3 871** | 30 610 | park lamp, correct human scale |
| Street lamp 02 | `…/street_lamp_02/street_lamp_02_1k.fbx` | FBX | — | — | variant |
| Painted wooden bench | `…/painted_wooden_bench/painted_wooden_bench_1k.fbx` | FBX | 1 165 × 497 × **889** | 630 | ✅ the park bench. 630 tris — trivial |
| Modular street seating | `…/modular_street_seating/modular_street_seating_1k.fbx` | FBX | **4 340** × 770 × 950 | 25 156 | multi-seat run |
| Modular chain-link fence | `…/modular_chainlink_fence/modular_chainlink_fence_1k.fbx` | FBX | **8 115** × 2 149 × **2 523** | 89 232 | 8.1 m panel — **tile, don't stretch** |
| Large iron gate | `…/large_iron_gate/large_iron_gate_1k.fbx` | FBX | 2 950 × 97 × **2 929** | 38 140 | park gate (walls+gate already exist per brief §6) |
| Metal trash can | `…/metal_trash_can/metal_trash_can_1k.fbx` | FBX | 1 847 × 556 × 906 | 13 960 | 1.85 m — ⚠ **over-scaled for a bin; scale to ~1.0 m** |
| Concrete road barrier | `…/concrete_road_barrier/concrete_road_barrier_1k.fbx` | FBX | 1 545 × 641 × 835 | 80 776 | park edging / flood defence |
| Fire hydrant | `…/fire_hydrant/fire_hydrant_1k.fbx` | FBX | 875 × 318 × 799 | 86 316 | correct period street furniture |
| Security camera 01 | `…/security_camera_01/security_camera_01_1k.fbx` | FBX | 170 × 554 × 286 | 13 571 | **`rigged`** — it may animate |
| Modular metal gutter | `…/modular_metal_gutter/modular_metal_gutter_1k.fbx` | FBX | 2 268 × 1 515 × 1 843 | 16 490 | path edging |
| **Moss 01** | `…/moss_01/moss_01_1k.fbx` | FBX | 839 × 300 × 299 | **246 170** | overgrowth. ⚠ heavy for 0.8 m |
| Dead tree trunk | `…/dead_tree_trunk/dead_tree_trunk_1k.fbx` | FBX | 3 051 × 278 × 290 | 101 802 | overgrowth / silhouette |
| Island tree 01 | `…/island_tree_01/island_tree_01_1k.fbx` | FBX | 12 464 × 4 819 × **5 027** | **3 729 692** | ⚠ **3.7 M tris.** Use sparingly, needs LODs |
| Shrub 01 | `…/shrub_01/shrub_01_1k.fbx` | FBX | 2 587 × 219 × 396 | **282 224** | ⚠ 282 k tris for a 2.6 m shrub — decimate hard |
| Grass medium 01 | `…/grass_medium_01/grass_medium_01_1k.fbx` | FBX | 7 266 × 1 259 × 1 177 | **1 606 633** | ⚠ **1.6 M tris.** Use as a *material reference*, not as placed geometry |
| ambientCG ground/mud/leaf | `https://ambientcg.com/view?id=Ground054` | textures | — | — | CC0, 2 013 materials available. ⚠ zip members are `<Set>_1K-JPG_<Map>.jpg` — **underscore** |

🔴 **PARK GAPS — no CC0 source found, author in Blender:**
- **Playground equipment** — nothing on Poly Haven, Kenney, ambientCG or OGA. Blend.
- **Wet-ground / puddle as GEOMETRY** — ambientCG has the *texture* (`Ground050` is the only
  `puddle` hit) but a puddle should be a Substrate wetness parameter over a ground material.
  **Do not model a puddle mesh.**
- **Fence mesh (wrought iron, park railing)** — `modular_chainlink_fence` is a *weld-mesh* industrial
  fence, visually wrong for a 1979 municipal park. Blend or use `large_iron_gate` framing.

### 4.2 `L_FactoryNight` — leather/shoe factory interior

**This level is the best served. `project_lighthouse` (112 models) is a workshop/industrial/domestic
prop set and is almost exactly this brief.** Use the collection as your shortlist.

| Asset | Exact URL / id | Format | Size (cm) | Tris | Notes |
|---|---|---|---|---|---|
| **Caged hanging light** ⭐ | `https://dl.polyhaven.org/file/ph-assets/Models/fbx/1k/caged_hanging_light/caged_hanging_light_1k.fbx` | FBX | — | — | ⭐ **the factory's signature light** |
| Industrial caged sconce ⭐ | `…/industrial_caged_sconce/industrial_caged_sconce_1k.fbx` | FBX | 1 210 × 389 × 913 | 26 576 | verified: 884 764 B, magic `4b 61 79 64 61 72 61` = **Kaydara FBX** |
| Industrial pipe lamp | `…/industrial_pipe_lamp/industrial_pipe_lamp_1k.fbx` | FBX | 183 × 262 × 364 | 8 626 | pipe-mounted |
| Mounted fluorescent lights | `…/mounted_fluorescent_lights/mounted_fluorescent_lights_1k.fbx` | FBX | 912 × 645 × **35** | 17 820 | ceiling strip |
| Portable searchlight | `…/portable_searchlight/portable_searchlight_1k.fbx` | FBX | 165 × 253 × 185 | 18 802 | — |
| **Modular air duct circular** ⭐ | `…/modular_airduct_circular_01/modular_airduct_circular_01_1k.fbx` | FBX | 4 171 × 1 463 × 1 324 | 14 280 | ⭐ ducting |
| Modular air duct rectangular | `…/modular_airduct_rectangular_01/…_1k.fbx` | FBX | — | — | ⭐ ducting |
| Modular industrial pipes 01 | `…/modular_industrial_pipes_01/…_1k.fbx` | FBX | 1 403 × 308 × 1 955 | 12 340 | ⭐ pipe runs |
| Modular pipes | `…/modular_pipes/modular_pipes_1k.fbx` | FBX | — | — | second pipe set |
| Steel frame shelves 01/02/03 | `…/steel_frame_shelves_01/steel_frame_shelves_01_1k.fbx` | FBX | 1 097 × 502 × **2 141** | 4 348 | ⭐ shelving, 2.14 m — correct |
| Worn metal rack | `…/worn_metal_rack/worn_metal_rack_1k.fbx` | FBX | — | — | shelving variant |
| Vintage cabinet 01 | `…/vintage_cabinet_01/vintage_cabinet_01_1k.fbx` | FBX | 2 022 × 670 × **2 235** | 61 096 | tall cabinet |
| Old military crate | `…/old_military_crate/old_military_crate_1k.fbx` | FBX | 1 815 × 979 × 301 | 10 476 | ⭐ crates |
| Plastic crate 01/02/03 | `…/plastic_crate_01/plastic_crate_01_1k.fbx` | FBX | 298 × 408 × 264 | 18 320 | stacked crates |
| `Barrel_01` / `Barrel_02` / `barrel_03` | `…/Barrel_01/Barrel_01_1k.fbx` | FBX | 563 × 563 × **880** | 2 682 | ⭐ **the project's 200 L reference drum — 88 cm. Case-sensitive id!** |
| Metal toolbox / metal tool chest | `…/metal_toolbox/metal_toolbox_1k.fbx` · `…/metal_tool_chest/metal_tool_chest_1k.fbx` | FBX | 685 × 407 × 652 (chest) | ~14 576 | chest is **`rigged`** |
| Tool cart | `…/tool_cart/tool_cart_1k.fbx` | FBX | 1 273 × 754 × 965 | 29 394 | — |
| Industrial storage cart | `…/industrial_storage_cart/industrial_storage_cart_1k.fbx` | FBX | 1 603 × 1 103 × 1 377 | 18 902 | — |
| Portable welding cart | `…/portable_welding_cart/portable_welding_cart_1k.fbx` | FBX | — | — | welding bay |
| Old military compressor | `…/old_military_compressor/old_military_compressor_1k.fbx` | FBX | 598 × 1 676 × 1 179 | 79 042 | ⭐ machinery |
| Drill press 01 / old drill press | `…/drill_press_01/…_1k.fbx` · `…/old_drill_press/…_1k.fbx` | FBX | — | — | ⭐ machinery |
| Industrial microscope | `…/industrial_microscope/industrial_microscope_1k.fbx` | FBX | 215 × 498 × 462 | 16 598 | — |
| Bench vice 01 | `…/bench_vice_01/bench_vice_01_1k.fbx` | FBX | — | — | workbench fitting |
| **Overhead crane** ⭐ | `…/overhead_crane/overhead_crane_1k.fbx` | FBX | **12 492** × 4 000 × 5 133 | 89 964 | ⭐ **12.5 m span** — read the ceiling height before placing |
| Modular electricity poles | `…/modular_electricity_poles/…_1k.fbx` | FBX | 13 119 × 1 957 × **7 000** | 200 610 | structural steel / cable posts |
| Modular electric cables | `…/modular_electric_cables/…_1k.fbx` | FBX | — | — | ⭐ cable runs |
| Power box 01 | `…/power_box_01/power_box_01_1k.fbx` | FBX | 377 × 418 × 503 | 21 272 | electrical, **`rigged`** |
| Circuit board | `…/circuit_board/circuit_board_1k.fbx` | FBX | 404 × 397 × 78 | 14 430 | — |
| Portable generator | `…/portable_generator/portable_generator_1k.fbx` | FBX | 818 × 564 × 577 | 26 419 | — |
| Leather (texture) | `https://ambientcg.com/view?id=Leather034C` | textures | — | — | CC0, **stitched** — closest to a shoe factory |
| Kenney **Factory Kit** | `https://kenney.nl/assets/factory-kit` | ZIP | — | — | ⛔ **STYLISED LOW-POLY — blockout only, see §6.1.** Tags: conveyor, belt, warehouse |
| Kenney **City Kit (Industrial)** | `https://kenney.nl/assets/city-kit-industrial` | ZIP | — | — | exterior shell. Same style warning |

🔴 **FACTORY GAPS:** **catwalk / walkway** — Poly Haven has ducting and pipes but **no catwalk mesh**;
ambientCG has none (`MetalWalkway014` is a *Material*). This is the one real geometry gap the factory
lane must author. **Stairs** — same gap. **Shoe machinery (lasting presses, sole stitchers)** — no CC0
source exists anywhere I checked; that is the factory's actual identity and it must be modelled.

### 4.3 `L_TowerNight` — utility / communications tower

| Asset | Exact URL / id | Format | Size (cm) | Tris | Notes |
|---|---|---|---|---|---|
| Modular industrial pipes 01 | `…/modular_industrial_pipes_01/…_1k.fbx` | FBX | 1 403 × 308 × 1 955 | 12 340 | riser pipes |
| Modular pipes | `…/modular_pipes/…_1k.fbx` | FBX | — | — | second set |
| Modular electric cables ⭐ | `…/modular_electric_cables/…_1k.fbx` | FBX | — | — | ⭐ cable runs — the tower's life |
| Modular electricity poles ⭐ | `…/modular_electricity_poles/…_1k.fbx` | FBX | 13 119 × 1 957 × **7 000** | 200 610 | ⭐ structural steel |
| Modular air duct circular | `…/modular_airduct_circular_01/…_1k.fbx` | FBX | 4 171 × 1 463 × 1 324 | 14 280 | vents / riser |
| **Utility box 01** ⭐ | `https://dl.polyhaven.org/file/ph-assets/Models/fbx/1k/utility_box_01/utility_box_01_1k.fbx` | FBX | 520 × 432 × **1 120** | 4 404 | ⭐ the tower's control cabinet |
| Utility box 02 | `…/utility_box_02/utility_box_02_1k.fbx` | FBX | — | — | variant |
| Power box 01 | `…/power_box_01/…_1k.fbx` | FBX | 377 × 418 × 503 | 21 272 | electrical |
| Wooden ladder / ladder sectioned | `…/wooden_ladder/…_1k.fbx` · `…/ladder_sectioned_01/…_1k.fbx` | FBX | 959 × 500 × 1 335 | 8 492 | tower access |
| Metal jerrycan | `…/metal_jerrycan/metal_jerrycan_1k.fbx` | FBX | 350 × 172 × 455 | 20 022 | maintenance |
| Outdoor table + chair set 01 | `…/outdoor_table_chair_set_01/…_1k.fbx` | FBX | — | — | ⭐ a maintenance landing at the base reads as *occupied* |
| Roll-up shutter door | `…/rollershutter_door/…_1k.fbx` | FBX | — | — | tower base enclosure |
| **Modular factory facade** ⭐ | `…/modular_factory_facade/…_1k.fbx` | FBX | **53 330** × 5 356 × **29 000** | 175 014 | ⭐ **53 m × 29 m shell** — see §6.2 |
| Ambient rust (texture) | `https://ambientcg.com/view?id=Metal055A` | textures | — | — | CC0 rusty iron surface. ⚠ **surface only — there is no rusty-iron BEAM mesh in ambientCG** |

🔴 **TOWER GAPS:** **valves** and **winches** — no CC0 source on any library I checked. **Brackets /
structural steel sections (I-beam, angle, gusset)** — no CC0 mesh; Kenney and Quaternius have
*low-poly* structural pieces, stylistically wrong for a hero tower. **Author in Blender.** This is the
level with the largest authored-geometry bill.

### 4.4 `L_HomeDawn` — Soviet *khrushchyovka* flat interior + courtyard

| Asset | Exact URL / id | Format | Size (cm) | Tris | Notes |
|---|---|---|---|---|---|
| **Modular urban apartments facade** ⭐ | `https://dl.polyhaven.org/file/ph-assets/Models/fbx/1k/modular_urban_apartments_facade/modular_urban_apartments_facade_1k.fbx` | FBX | **51 530** × 6 665 × **17 000** | 118 215 | ⭐⭐ **a 51.5 m × 17 m block = ~5 storeys. This IS a khrushchyovka.** Verified 200 at 1k & 2k |
| Painted wooden sofa | `…/painted_wooden_sofa/…_1k.fbx` | FBX | 2 452 × 787 × 1 281 | 5 826 | ⭐ the flat's main seating |
| Painted wooden cabinet | `…/painted_wooden_cabinet/…_1k.fbx` | FBX | 1 195 × 617 × 1 182 | 2 227 | ⭐ wall storage |
| Painted wooden nightstand | `…/painted_wooden_nightstand/…_1k.fbx` | FBX | — | — | — |
| Painted wooden shelves | `…/painted_wooden_shelves/…_1k.fbx` | FBX | — | — | — |
| Old bed frame | `…/old_bed_frame/…_1k.fbx` | FBX | 905 × 2 002 × 1 201 | 49 990 | bedroom |
| Vintage day bed | `…/vintage_day_bed/…_1k.fbx` | FBX | 1 973 × 855 × 1 127 | 2 715 | sofa bed |
| **Television 02** ⭐ | `https://dl.polyhaven.org/file/ph-assets/Models/fbx/1k/television_02/television_02_1k.fbx` | FBX | 400 × 350 × 411 | 2 310 | ⭐ period-correct set, trivially cheap |
| Vintage radio transceiver | `…/vintage_radio_transceiver/…_1k.fbx` | FBX | 618 × 418 × 434 | 42 350 | verified 200 at 1k & 2k |
| Vintage microwave | `…/vintage_microwave/…_1k.fbx` | FBX | 1 074 × 746 × 526 | 8 120 | ⭐ **appliance** — period kitchen |
| Vintage electric kettle | `…/vintage_electric_kettle/…_1k.fbx` | FBX | — | — | ⭐ kettle |
| **Pot enamel 01** ⭐ | `https://dl.polyhaven.org/file/ph-assets/Models/fbx/1k/pot_enamel_01/pot_enamel_01_1k.fbx` | FBX | 263 × 180 × 178 | 11 416 | ⭐⭐ **ENAMEL. The prior doc listed enamel as a TOTAL GAP** (`ASSET_LICENSING_DECISION.md` §6.5: `q=enamel → 0`, *"Bespoke"*). It exists, CC0, on Poly Haven. Verified 200 |
| Plastic thermos / modified thermos | `…/plastic_thermos/…_1k.fbx` · `…/modified_thermos/…_1k.fbx` | FBX | — | — | kitchen |
| School desk / school chair | `…/SchoolDesk_01/…_1k.fbx` · `…/SchoolChair_01/…_1k.fbx` | FBX | 712 × 546 × 883 (desk) | 4 162 | ⚠ case-sensitive ids |
| Metal stool 01 | `…/metal_stool_01/…_1k.fbx` | FBX | 352 × 355 × 883 | 8 334 | communal kitchen |
| Throw pillows 01 | `…/throw_pillows_01/…_1k.fbx` | FBX | 1 022 × 627 × 450 | 6 362 | softens the flat |
| Roll-up shutter window 01/02/03 | `…/rollershutter_window_01/…_1k.fbx` | FBX | 5 100 × 300 × 1 851 (01) | 1 104 | ⭐ Soviet window shutters. 1 104 tris |
| Modular fire escape | `…/modular_fire_escape/…_1k.fbx` | FBX | 6 661 × 1 421 × **9 757** | 11 322 | ⭐ **communal-building fitting** — exactly the brief |
| Exterior AC unit | `…/exterior_aircon_unit/…_1k.fbx` | FBX | 1 800 × 374 × 928 | 18 986 | ⛔ **anachronism** — see §6.3 |
| Curtain | — | — | — | — | 🔴 **no curtain model on any cleared library.** Cloth: author, or a Substrate alpha-cut card |
| Wallpaper (texture) | `https://ambientcg.com/view?id=Wallpaper001A` | textures | — | — | CC0. ✅ **prefer this over the Fab `Vintage Floral Wallpaper`, which is CC BY 4.0 with a mandatory credit** |
| Linoleum | `https://ambientcg.com/view?id=Carpet016` | textures | — | — | prior doc's "last true hole"; retint |
| Kenney **Furniture Kit** | `https://kenney.nl/assets/furniture-kit` | ZIP | — | — | ⛔ **STYLISED — blockout only, §6.1** |
| Kenney **Modular Buildings** | `https://kenney.nl/assets/modular-buildings` | ZIP | — | — | ⛔ same |
| Kenney **City Kit (Suburban)** | `https://kenney.nl/assets/city-kit-suburban` | ZIP | — | — | ⛔ same |

---

## 5. ⚠ GENERIC GOTCHAS — these will bite all four lanes at once

1. **⛔ `Content/` is not mine and not yours.** Only the placement lanes write there. A half-downloaded
   asset in `Content/` is worse than no asset. Stage to `%TEMP%` or `_staging/`, verify, then move.

2. **Poly Haven ids are CASE-SENSITIVE.** `barrel_01` → 404, `Barrel_01` → 200, `BARREL_01` → 404.
   A wrong-case id is **byte-for-byte indistinguishable from "asset does not exist."** 34 ids are
   mixed-case (full list in §2.1). **Always copy the id verbatim out of the API response.**

3. **⛔ The ambientCG underscore trap (brief §3) applies to *you*, not just to last wave's lane.**
   Zip members are `<Set>_1K-JPG_<Map>.jpg` — **underscore** before the resolution.
   `-1K-JPG_` finds **0 of 5**; `_1K-JPG_` finds all 5. A wrong-looking glob that matches nothing
   looks exactly like a failed download. **Prove the instrument before reporting zero.**

4. **Poly Haven has no OBJ.** Only `blend`, `fbx`, `gltf`, `usd`. The UE importer takes FBX/OBJ only,
   so **FBX is the operative format** — and that is fine.

5. **⚠ Poly Haven models ship with SEPARATE texture maps, not embedded.** The `.fbx` alone is an
   untextured mesh. Maps come from `https://api.polyhaven.com/files/{id}`:
   Diffuse = `.jpg`, **Metal / Roughness / Normals = `.exr`**, and there are **two** normal maps —
   `nor_gl` (OpenGL/+Y) and `nor_dx` (DirectX/−Y). **Pick the one matching the engine convention and
   say which in the log.** Downloading only the FBX gives you a grey prop and no warning.

6. **Import scale is 1.0, NEVER 100** (brief §3). The Interchange importer already converts m→cm.
   At 100 the reference drum becomes 8 800 cm. **And use §2.2: the API `dimensions` value in cm is
   what you will measure after import — compare against it and you have caught the error without
   opening the editor.**

7. **Do not crawl `polyhaven.com` HTML.** The ToS prohibits *"web scraping or data mining without
   express permission"* (§3.2) while **explicitly sanctioning `api.polyhaven.com`** (§5). Use the
   API and the `dl.polyhaven.org` CDN. This is a licence/ToS distinction, not a style preference.

8. **A 404 is ambiguous.** It means *wrong case* **or** *wrong resolution* **or** *asset absent*.
   Confirm via `https://api.polyhaven.com/info/{id}` before reporting a gap.

9. **⚠ Four agents will hit the same two 2 000+ poly fire hydrants and 80 k-tri barriers.** Agree
   instance-rotation rules before mass placement, or the park will read as copy-paste.

10. **Poly Pizza: use the website, not the API.** `api.poly.pizza/v1.1/*` → **401**. The model page's
    `<uuid>.glb` becomes `<uuid>.zip` → contains the FBX. The `Login` link in the page header is
    navigation, **not** a gate. The page itself states *"No login required."*

11. **Poly Pizza's "CC0" badge is not always CC0.** It mirrors the uploader's claim. The Quaternius
    birches are badged CC0 but Quaternius's own licence is **QAL v1.0**. **Record the stricter one.**

12. **Kenney download URLs are not guessable.** They are
    `https://kenney.nl/media/pages/assets/{slug}/{hash}/{slug}_{ver}.zip` with a **per-pack,
    per-build hash** behind a *"Continue without donating…"* click-through. **Scrape the href from the
    pack page**; a constructed URL 404s. Still anonymous — verified 200, 4 511 890 B, magic
    `50 4b 03 04`.

13. **⚠ Poly Haven foliage is a performance trap.** `grass_medium_01` = **1 606 633 tris**,
    `island_tree_01` = **3 729 692 tris**, `shrub_01` = **282 224 tris** for a 2.6 m shrub.
    Foliage is a *cover* mechanic (GDD §2.4) so you will want a lot of it — **decimate, or use Nanite
    Foliage** (`r.Nanite.Foliage=True` is already authored at `Config/DefaultEngine.ini:363`; brief §6
    confirms it exists in 5.8, experimental, off by default). **Decide this once, for all four lanes.**

14. **Import under a FRESH name** — `get_bounds`/`get_triangle_count` return **stale** values on a
    reused asset path (brief §3). Verify, then move into place.

15. **Never swallow an import exception silently.** A bare `except: return None` around
    `get_editor_property("bounds")` previously turned a crash into a silent "bounds unreadable"
    80 lines later, then **0 imports, then a clean exit** (brief §3). Four lanes reporting
    "imported successfully" from a script that printed nothing is the same failure.

---

## 6. WHAT **NOT** TO USE

### 6.1 ⛔ Kenney as hero geometry — style, not licence
Kenney is **CC0 and legally perfect**, and I cleared it above. But the models are **low-poly,
flat-shaded, clean-colour, toy-like**. Dropped raw into a rain-soaked 1979 Soviet horror game they
will read as a cartoon and break the fiction instantly.
**Use Kenney for: blockout, mass, silhouettes, cable/pipe/structure runs, anything seen in shadow or
at distance, anything that will be material-swapped.** ⛔ **Do not use for: hero props, anything the
player examines closely, or the khrushchyovka facade** — the period and the silhouette are the whole
point of `L_HomeDawn`.

### 6.2 ⛔ `modular_factory_facade` / `modular_urban_apartments_facade` as a *finished* shell
Both are excellent and both are **enormous** (53 m × 29 m and 51.5 m × 17 m). Two traps:
- Their **top face is a hard shell** — a box placed over an interior will block the sky and read as
  an unlit void. Use them for **exterior massing seen from the park**, or slice them.
- The brief records the tower/home shells as missing. These two are the cheapest fix, **but neither
  is a `L_TowerNight` interior** — the tower is 9 757 cm tall on `modular_fire_escape` terms, and
  neither facade is a tower. **Do not let a facade become the tower by accident.**

### 6.3 ⛔ Anachronisms — reject on historical grounds
- **`exterior_aircon_unit`** — split-system AC is not a 1979 Soviet khrushchyovka fitting. The flat
  gets a **kitchen window**, not a wall-mounted condenser. Do not place it in `L_HomeDawn`.
- **`bolt_action_rifle_7_62`** *is* period-plausible (7.62×39 Mosin) — but it is a **weapon** and
  belongs to no level in this brief. Do not place it; it is listed only so nobody "discovers" it.
- Kenney's sci-fi/fantasy/dungeon/pirate/spacestation kits are categorically wrong. Not on this list.

### 6.4 ⛔ Rejected sources — with the reason

| Source | Why rejected |
|---|---|
| **Sketchfab** | **Download endpoint returns HTTP 401 anonymously** (measured, this session). Browse API is 200, which is *not* permission. ⛔ **Login = owner's decision, not an agent's.** The birch moved to Poly Pizza instead — no login needed, so no decision required. |
| **Fab / Quixel Megascans** | Commercial marketplace. The brief keeps marketplaces rejected; the 2026-09-25 lane's 23-listing clearance also recorded an unresolved hole — *the binding Fab EULA text was never served* (`/eula` says *"the full text… below"* and there is nothing below). **Nothing in this brief needs Fab.** ambientCG + Poly Haven cover it under better licences. |
| **Unity Asset Store** | Marketplace + account. |
| **CGTrader / TurboSquid / Free3D / Freecreat** | Marketplaces, account required, per-listing licence variance. |
| **Meshy AI / Tripo AI** | Account + credits, AI-generated, and the licence on AI-generated output is exactly the ambiguity the brief rejects. |
| **Pixabay 3D** | "Royalty-free, no attribution required" is **Pixabay's own custom licence, not CC0**, and it carries use restrictions. Not verified this session beyond the search snippet — **do not clear it on a snippet.** |
| **BlenderKit** | Login required for download. |
| **Mixamo / Adobe** | Login required. |
| **Blendswap** | Login required. |
| **itch.io (in general)** | ⚠ **UNVERIFIED, not rejected.** `quaternius.itch.io/downtown-city-megakit` returned 200 and its server HTML contains **no login/sign-in string** — but the download button is JS-rendered, so I could not complete a download. **If a lane needs it, one agent tests it once and reports; do not four lanes each burn a login prompt.** |

### 6.5 ⚠ Quaternius — cleared on licence, UNVERIFIED on retrieval. Use only as a backstop.
**QAL v1.0 is not CC0** and I want that on the record, because "no credit required" reads like CC0 and
is not. Read in full this session:
- §2 grants *"worldwide, royalty-free… perpetual"* rights to *"Use, copy, and modify the Assets"*,
  *"Incorporate the Assets (in original or modified form) into a Product"*, and to *"Publish,
  distribute, sell, sublicense, and otherwise commercially exploit that Product, without owing us any
  fee, royalty, or credit."*
- §3(a) prohibits **only** reselling/redistributing the assets standalone as an asset pack — and
  says explicitly *"This restriction applies regardless of how much the Assets have been modified"*
  **and** *"It does not restrict distributing a completed Product that merely incorporates the
  Assets (see Section 2)."*
- §7: changes are not retroactive; the version in force at acquisition governs.

**So the derivative-work clause is, on the face of it, CLEAR** — it permits modification and
commercial shipping, and prohibits only standalone redistribution. That is the "specific reason" the
brief asks for to reconsider a previously-rejected source. **But two cautions:** it is a bespoke
licence, not a standard one, so a lane should not cite it as "CC0" in the provenance log; and
**retrieval is UNVERIFIED** — the pack pages link to a `drive.google.com/drive/folders/…` listing and
to itch.io, and I completed neither. **Poly Pizza hosts many of the same Quaternius models as
individual FBX-in-ZIP downloads that I *have* verified anonymously — prefer that route.**

---

## 7. THE UNVERIFIED REGISTER — what I did not check

Stated plainly, because an unverified row is a hole in the register, not a rounding error.

| # | Gap | How big | What closes it |
|---|---|---|---|
| U1 | **Kenney pack list is not exhaustively enumerated.** I read 4 catalogue pages of 3D packs (~65) but did not open each pack's contents, so **I do not know what mesh is inside `Furniture Kit` or `Factory Kit`** | Medium — it decides whether Kenney is usable for a given prop | One agent downloads 2 packs to `%TEMP%` and lists the OBJ/GLB names. Not needed for the main plan. |
| U2 | **Quaternius retrieval** | Low — Poly Pizza covers the same author | One agent clicks through the Drive folder once |
| U3 | **itch.io anonymous download** | Low — same | One agent, one download, report back |
| U4 | **Poly Pizza: only the one birch was proven end-to-end.** The other 6 birch URLs are read off the page's "Suggested" list and are **not** individually probed | Low — same site, same mechanism | Probe the `<uuid>.zip` on the dead-birch page before relying on it |
| U5 | **The FBX's real-world scale is unmeasured.** I have the file and its FBX version (7400) but did **not** parse the mesh to measure it | Medium — the birch's height is unknown | Import once to `%TEMP%`-staged path, measure against a 164 cm capsule, record. **The dead birch is the one to size, not all 7.** |
| U6 | **Pixabay 3D licence terms** | None for this plan — not recommended | — |
| U7 | **`Content/Art` naming** — I did not inspect the project's existing asset folder conventions, so I cannot promise these ids won't collide with imported names | Low | Whoever imports first sets the convention; use a `PH_` prefix |

**I did not download into `Content/`.** One 39 608 B ZIP was fetched to
`%TEMP%\opencode\pizza_probe\`, its entries listed, and the directory deleted. I did not touch the
editor, UBT, `Config/`, or any file I do not own. `git status --porcelain` confirmed before writing
that `Research/asset_sources_wave_2026-09-30.md` was unclaimed.

---

## 8. THE 60-SECOND VERSION FOR A LANE THAT IS OUT OF TIME

1. **Go to Poly Haven.** CC0, no login, 521 models, and the API tells you the real size in cm
   **before** you download. Build the FBX URL from the id — **case-sensitive**.
2. **Need a birch?** `https://poly.pizza/m/RieYOsjDj8` (dead) or `/k6cozoNfLH` (leafy) → swap the
   page's `<uuid>.glb` for `<uuid>.zip` → `BirchTree_1.fbx`. No login.
3. **Need a texture?** ambientCG, CC0, and remember `_1K-JPG_` with an **underscore**.
4. **Need mass/blockout?** Kenney, CC0, scrape the zip href — but never as hero geometry.
5. **Did not find it?** It is a Blender job. Say so in your report rather than reaching for a
   marketplace or a login.
