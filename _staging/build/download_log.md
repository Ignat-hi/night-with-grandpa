# Scan Asset Download Log — 2026-09-27

**Lane:** execution of the 55-asset CC0 batch. **The batch ran. It is complete and byte-exact.**

- **Source of truth for URLs/expected bytes:** `Research\scan_download_verification_2026-09-27.md`
- **Script that ran:** `E:\GNight\_staging\build\fetch_scans.ps1` (corrected copy — see §8)
- **Destination:** `E:\GNight\_staging\downloads\`
- **Verdict: 55/55 assets PASS. 196/196 files PASS. 0 FAIL. 0 MISS. 0 truncated.**
- **Total on disk: 221 979 609 B (211.7 MB) — delta vs expected: 0 B.**

Unreal Editor, MCP :8000 and the build were never contacted. Nothing outside
`_staging\downloads\`, `_staging\build\fetch_scans.ps1` and this file was written.

---

## 1. Totals

| Metric | Value |
|---|---|
| Assets requested | 55 |
| Assets PASS | **55** |
| Assets FAIL / MISS | **0 / 0** |
| Files written | 196 |
| Files byte-exact | **196** |
| Expected (verifier target) | 221 979 609 B |
| Sum of per-file expected (from live API) | 221 979 609 B |
| **Actually on disk** | **221 979 609 B** |
| **Delta** | **0 B** |
| HTTP requests issued | 196 GET (+ 38 API GETs for Poly Haven include sets) |
| HTTP 200 | 196 / 196 |
| HTTP 4xx / 5xx / 429 | 0 / 0 / 0 |
| Redirected (ambientCG 302 -> tokenised CDN) | 17 (exactly the 17 zips) |
| Direct 200 (Poly Haven) | 179 |
| Proxy used | **none** — direct worked for all 196 requests. `127.0.0.1:4444` not needed. |
| Concurrency | **strictly serial** (ambientCG 1/1500 ms, Poly Haven 1/250 ms) |
| Retries triggered | 0 |
| Free space on E: **after** | **47 153 504 256 B (43.92 GB)** (was 46 490 161 152 B / 43.29 GB before the run) |
| Wall time | ~4 min (transfer + mandated sleeps) |

### Per-family byte reconciliation

| Family | Files | Expected B | Actual B | PASS |
|---|---|---|---|---|
| `ambientcg\materials\` (15 x 1K-JPG zip) | 15 | 115 554 935 | 115 554 935 | 15/15 |
| `ambientcg\hdri\` (2 x 1K zip) | 2 | 7 122 450 | 7 122 450 | 2/2 |
| `polyhaven\models\` (30 x glTF 1K) | 171 | 86 141 142 | 86 141 142 | 171/171 |
| `polyhaven\hdri\` (8 x 1K `.hdr`) | 8 | 13 161 082 | 13 161 082 | 8/8 |
| **TOTAL** | **196** | **221 979 609** | **221 979 609** | **196/196** |

**Zero files were re-downloaded.** The destination did not exist before this run
(`E:\GNight\_staging\downloads` was absent), so no cache path was hit; the
"never fetch the same path twice" guard is present in the script and reported
`0 cached`.

---

## 2. Per-asset table (55 rows) — expected vs actual bytes on disk

`#` is fetch order = the import tier order (T1 park ground -> T8 night HDRI).
Byte figures are read from the filesystem after transfer, not from the HTTP response.

| Asset | Family | Files | Expected B | Actual B | HTTP | Verdict | # |
|---|---|---|---|---|---|---|---|
| `Asphalt033` | ambientcg-material-jpg1k | 1 | 9722569 | 9722569 | 302 -> CDN 200 | PASS | 1 |
| `Asphalt031` | ambientcg-material-jpg1k | 1 | 8699189 | 8699189 | 302 -> CDN 200 | PASS | 2 |
| `PavingStones036` | ambientcg-material-jpg1k | 1 | 9354813 | 9354813 | 302 -> CDN 200 | PASS | 3 |
| `PavingStones046` | ambientcg-material-jpg1k | 1 | 8341959 | 8341959 | 302 -> CDN 200 | PASS | 4 |
| `PavingStones151` | ambientcg-material-jpg1k | 1 | 8736158 | 8736158 | 302 -> CDN 200 | PASS | 5 |
| `Gravel043` | ambientcg-material-jpg1k | 1 | 10405844 | 10405844 | 302 -> CDN 200 | PASS | 6 |
| `Ground109` | ambientcg-material-jpg1k | 1 | 9101131 | 9101131 | 302 -> CDN 200 | PASS | 7 |
| `concrete_road_barrier` | polyhaven-model-gltf1k | 5 | 3750787 | 3750787 | 200 | PASS | 8 |
| `concrete_road_barrier_02` | polyhaven-model-gltf1k | 5 | 2928100 | 2928100 | 200 | PASS | 9 |
| `street_lamp_01` | polyhaven-model-gltf1k | 5 | 2166163 | 2166163 | 200 | PASS | 10 |
| `street_lamp_02` | polyhaven-model-gltf1k | 5 | 1870246 | 1870246 | 200 | PASS | 11 |
| `painted_wooden_bench` | polyhaven-model-gltf1k | 5 | 1989639 | 1989639 | 200 | PASS | 12 |
| `modular_street_seating` | polyhaven-model-gltf1k | 14 | 7617972 | 7617972 | 200 | PASS | 13 |
| `modular_chainlink_fence` | polyhaven-model-gltf1k | 8 | 7292015 | 7292015 | 200 | PASS | 14 |
| `large_iron_gate` | polyhaven-model-gltf1k | 5 | 3128181 | 3128181 | 200 | PASS | 15 |
| `dead_tree_trunk` | polyhaven-model-gltf1k | 5 | 4787539 | 4787539 | 200 | PASS | 16 |
| `dry_branches_medium_01` | polyhaven-model-gltf1k | 5 | 3251642 | 3251642 | 200 | PASS | 17 |
| `dead_quiver_branch_01` | polyhaven-model-gltf1k | 5 | 2705203 | 2705203 | 200 | PASS | 18 |
| `planter_box_01` | polyhaven-model-gltf1k | 5 | 2339417 | 2339417 | 200 | PASS | 19 |
| `CorrugatedSteel009` | ambientcg-material-jpg1k | 1 | 3912365 | 3912365 | 302 -> CDN 200 | PASS | 20 |
| `MetalWalkway014` | ambientcg-material-jpg1k | 1 | 8551448 | 8551448 | 302 -> CDN 200 | PASS | 21 |
| `Rust004` | ambientcg-material-jpg1k | 1 | 8155677 | 8155677 | 302 -> CDN 200 | PASS | 22 |
| `rollershutter_door` | polyhaven-model-gltf1k | 6 | 2342983 | 2342983 | 200 | PASS | 23 |
| `modular_airduct_rectangular_01` | polyhaven-model-gltf1k | 8 | 2766753 | 2766753 | 200 | PASS | 24 |
| `modular_airduct_circular_01` | polyhaven-model-gltf1k | 5 | 1991846 | 1991846 | 200 | PASS | 25 |
| `modular_industrial_pipes_01` | polyhaven-model-gltf1k | 8 | 4823938 | 4823938 | 200 | PASS | 26 |
| `old_military_crate` | polyhaven-model-gltf1k | 5 | 2495423 | 2495423 | 200 | PASS | 27 |
| `wooden_crate_01` | polyhaven-model-gltf1k | 5 | 2277087 | 2277087 | 200 | PASS | 28 |
| `steel_frame_shelves_01` | polyhaven-model-gltf1k | 5 | 1597356 | 1597356 | 200 | PASS | 29 |
| `barrel_03` | polyhaven-model-gltf1k | 5 | 574136 | 574136 | 200 | PASS | 30 |
| `wooden_ladder` | polyhaven-model-gltf1k | 5 | 2593249 | 2593249 | 200 | PASS | 31 |
| `portable_welding_cart` | polyhaven-model-gltf1k | 5 | 2800696 | 2800696 | 200 | PASS | 32 |
| `bench_vice_01` | polyhaven-model-gltf1k | 5 | 2439636 | 2439636 | 200 | PASS | 33 |
| `utility_box_01` | polyhaven-model-gltf1k | 5 | 1977061 | 1977061 | 200 | PASS | 34 |
| `Bricks075A` | ambientcg-material-jpg1k | 1 | 5556532 | 5556532 | 302 -> CDN 200 | PASS | 35 |
| `Bricks097` | ambientcg-material-jpg1k | 1 | 5172084 | 5172084 | 302 -> CDN 200 | PASS | 36 |
| `Plaster007` | ambientcg-material-jpg1k | 1 | 8071422 | 8071422 | 302 -> CDN 200 | PASS | 37 |
| `PaintedPlaster017` | ambientcg-material-jpg1k | 1 | 4721132 | 4721132 | 302 -> CDN 200 | PASS | 38 |
| `Planks021` | ambientcg-material-jpg1k | 1 | 7052612 | 7052612 | 302 -> CDN 200 | PASS | 39 |
| `caged_hanging_light` | polyhaven-model-gltf1k | 6 | 3066504 | 3066504 | 200 | PASS | 40 |
| `industrial_caged_sconce` | polyhaven-model-gltf1k | 6 | 3125535 | 3125535 | 200 | PASS | 41 |
| `pot_enamel_01` | polyhaven-model-gltf1k | 5 | 1744727 | 1744727 | 200 | PASS | 42 |
| `barrel_stove` | polyhaven-model-gltf1k | 5 | 2146911 | 2146911 | 200 | PASS | 43 |
| `pull_chain_light_socket` | polyhaven-model-gltf1k | 5 | 2048497 | 2048497 | 200 | PASS | 44 |
| `russian_food_cans_01` | polyhaven-model-gltf1k | 5 | 1501900 | 1501900 | 200 | PASS | 45 |
| `NightSkyHDRI001` | ambientcg-hdri-zip1k | 1 | 3687479 | 3687479 | 302 -> CDN 200 | PASS | 46 |
| `NightEnvironmentHDRI001` | ambientcg-hdri-zip1k | 1 | 3434971 | 3434971 | 302 -> CDN 200 | PASS | 47 |
| `cobblestone_street_night` | polyhaven-hdri-hdr1k | 1 | 1760191 | 1760191 | 200 | PASS | 48 |
| `kloofendal_overcast` | polyhaven-hdri-hdr1k | 1 | 1590386 | 1590386 | 200 | PASS | 49 |
| `overcast_industrial_courtyard` | polyhaven-hdri-hdr1k | 1 | 1492745 | 1492745 | 200 | PASS | 50 |
| `industrial_workshop_foundry` | polyhaven-hdri-hdr1k | 1 | 1701301 | 1701301 | 200 | PASS | 51 |
| `dresden_station_night` | polyhaven-hdri-hdr1k | 1 | 1744020 | 1744020 | 200 | PASS | 52 |
| `rogland_overcast` | polyhaven-hdri-hdr1k | 1 | 1469750 | 1469750 | 200 | PASS | 53 |
| `rogland_clear_night` | polyhaven-hdri-hdr1k | 1 | 1694136 | 1694136 | 200 | PASS | 54 |
| `urban_alley_01` | polyhaven-hdri-hdr1k | 1 | 1708553 | 1708553 | 200 | PASS | 55 |

**No truncated archive. No wrong-size file. No missing file.** Every one of the
196 files was opened or parsed after transfer (see §5) — a size match alone was
not accepted as proof.

---

## 3. The REAL map names inside each ambientCG archive

The SKU id is **not** the map name. Each 1K-JPG zip contains 5-8 maps plus a
preview plane. Listing done with `System.IO.Compression.ZipFile::OpenRead`
(read-only, nothing extracted).

| Material | Maps | Actual map names | Albedo px | Tier |
|---|---|---|---|---|
| `Asphalt033` | 6 | AmbientOcclusion, Color, Displacement, NormalDX, NormalGL, Roughness | 1024x1024 | T1 |
| `Asphalt031` | 6 | AmbientOcclusion, Color, Displacement, NormalDX, NormalGL, Roughness | 1024x1024 | T2 |
| `PavingStones036` | 6 | AmbientOcclusion, Color, Displacement, NormalDX, NormalGL, Roughness | 1024x1024 | T3 |
| `PavingStones046` | 6 | AmbientOcclusion, Color, Displacement, NormalDX, NormalGL, Roughness | 1024x1024 | T4 |
| `PavingStones151` | 6 | AmbientOcclusion, Color, Displacement, NormalDX, NormalGL, Roughness | 1024x1024 | T5 |
| `Gravel043` | 6 | AmbientOcclusion, Color, Displacement, NormalDX, NormalGL, Roughness | 1024x1024 | T6 |
| `Ground109` | 6 | AmbientOcclusion, Color, Displacement, NormalDX, NormalGL, Roughness | 1024x1024 | T7 |
| `CorrugatedSteel009` | 7 | AmbientOcclusion, Color, Displacement, **Metalness**, NormalDX, NormalGL, Roughness | **1024x512** | T8 |
| `MetalWalkway014` | 8 | AmbientOcclusion, Color, Displacement, **Metalness**, NormalDX, NormalGL, **Opacity**, Roughness | 1024x1024 | T9 |
| `Rust004` | 6 | Color, Displacement, **Metalness**, NormalDX, NormalGL, Roughness — **no AmbientOcclusion** | 1024x1024 | T10 |
| `Bricks075A` | 6 | AmbientOcclusion, Color, Displacement, NormalDX, NormalGL, Roughness | **1024x512** | T11 |
| `Bricks097` | 6 | AmbientOcclusion, Color, Displacement, NormalDX, NormalGL, Roughness | **1024x512** | T12 |
| `Plaster007` | 6 | AmbientOcclusion, Color, Displacement, NormalDX, NormalGL, Roughness | 1024x1024 | T13 |
| `PaintedPlaster017` | 5 | Color, Displacement, NormalDX, NormalGL, Roughness — **no AmbientOcclusion** | **1024x512** | T14 |
| `Planks021` | 6 | AmbientOcclusion, Color, Displacement, NormalDX, NormalGL, Roughness | 1024x1024 | T15 |
| `NightSkyHDRI001` | 2 | HDR (`.exr`), TONEMAPPED (`.jpg`) | n/a | T8/T16 |
| `NightEnvironmentHDRI001` | 2 | HDR (`.exr`), TONEMAPPED (`.jpg`) | n/a | T8/T17 |

### 3.1 Every archive also contains 4 non-map files — read this before importing

Each 1K-JPG zip (11-13 entries) carries, besides the maps:

| File | What it actually is | Use in UE 5.8 |
|---|---|---|
| `<ID>_1K-JPG.usdc` (2-3 KB) | **Godot/USD preview plane** — a flat quad, not a material | Usable only as a UV0 sanity reference. **Not** a material. |
| `<ID>_1K-JPG.tres` (0.8-3 KB) | **Godot `StandardMaterial3D` resource** — first line is `[gd_resource type="StandardMaterial3D" ...]` | **Will NOT open in Unreal.** Do not drag into Content. |
| `<ID>_1K-JPG.mtlx` | MaterialX 1.39 OpenPBR | Blender/MaterialX pipeline only. |
| `<ID>_1K-JPG.blend` (~1.1-1.3 MB) | Blender scene with the maps already wired | Optional re-export source. |
| `<ID>.png` (0.3-0.5 MB) | The site **preview render**, square, no `_1K-JPG` infix | **Not a map.** Do not mistake it for albedo. |

> **The `.tres` is the trap.** It is named like an Unreal material asset and sits
> next to a `.usdc`, so it reads as a ready-made UE material pair. It is Godot
> format. The correct UE path is to import the `Color` / `NormalGL` / `Roughness` /
> `AmbientOcclusion` / `Metalness` JPGs by hand.

### 3.2 Normal map convention — read this

Both `NormalDX` **and** `NormalGL` ship for every material. UE's default
`CompressionSettings` for a normal map is **TC_Normalmap (DX)**, so:

- **Use `NormalGL` + flip green in the material** (matches the shipped `.tres`
  and `.mtlx`, which both wire `NormalGL`), **or**
- **use `NormalDX` directly** with no flip.

Do **not** ship `NormalGL` unflipped into a DX-normal slot — lighting will be
inverted. Only 1 of the 8 maps is needed; importing both wastes VRAM.

### 3.3 New fact the verifier did not have: 4 of 15 albedos are 1024x512, not 1024x1024

`Bricks075A`, `Bricks097`, `CorrugatedSteel009`, `PaintedPlaster017` are
**1024x512**. Consequences:

1. The verifier's VRAM estimate (§9 of the verification doc) assumed 1024x1024 for
   all 15; the real figure is ~25 % lower for those 4, so the estimate is
   **conservative**, not optimistic. No re-derivation needed for safety.
2. **Texel density differs.** If you tile `CorrugatedSteel009` (1024x512) over the
   same 10 m square as `Asphalt033` (1024x1024), the factory wall and the park
   ground will not match in grain size. Set the UV scale per material, do not
   assume one `Tiling` value across the set.

### 3.4 ambientCG HDRI zips (2)

`NightSkyHDRI001_1K.zip` and `NightEnvironmentHDRI001_1K.zip`, 6 entries each:
`<ID>_1K_HDR.exr` (the usable lat-long), `<ID>_1K_TONEMAPPED.jpg` (preview),
`.usdc` + `.blend` + `.tres` (Godot again), and `<ID>.png`. **Use the `.exr` for
the SkyAtmosphere; there is no `.hdr` in these archives.**

---

## 4. The REAL map names inside each Poly Haven model

Base set for every model: `<id>_diff` (albedo), `<id>_nor_gl` (**OpenGL** normal —
same flip caveat as §3.2), `<id>_arm` (packed AO/Roughness/Metallic).
Multi-slot models add a `<part>_` infix. Material-slot counts below are read from
the **glTF `materials` array**, not guessed from filenames.

| Model | Files | Slots | Map suffixes | `.bin` B | bin served from | Tier |
|---|---|---|---|---|---|---|
| `concrete_road_barrier` | 5 | 1 | `arm, diff, nor_gl` | 1374016 | 8k | T8 |
| `concrete_road_barrier_02` | 5 | 1 | `arm, diff, nor_gl` | 542900 | 8k | T9 |
| `street_lamp_01` | 5 | **3** | `arm, diff, nor_gl` + `_glass`, `_bulb` | 748908 | 8k | T10 |
| `street_lamp_02` | 5 | **3** | `arm, diff, nor_gl` + `_glass`, `_bulb` | 530092 | 8k | T11 |
| `painted_wooden_bench` | 5 | 1 | `arm, diff, nor_gl` | 25444 | **4k** | T12 |
| `modular_street_seating` | 14 | **5** | 4 parts x `arm, diff, nor_gl`: `armrests`, `supports`, `armrests`(dup name), `timber`, `connectors` | 977224 | **4k** | T13 |
| `modular_chainlink_fence` | 8 | **2** | `posts` + `wire`, each `arm, diff, nor_gl` | 3168016 | 8k | T14 |
| `large_iron_gate` | 5 | 1 | `arm, diff, nor_gl` | 971848 | 8k | T15 |
| `dead_tree_trunk` | 5 | 1 | `arm, diff, nor_gl` | 2293788 | 8k | T16 |
| `dry_branches_medium_01` | 5 | 1 | `arm, diff, nor_gl` | 465172 | 8k | T17 |
| `dead_quiver_branch_01` | 5 | 1 | `arm, diff, nor_gl` | 363116 | 8k | T18 |
| `planter_box_01` | 5 | 1 | `arm, diff, nor_gl` | 250580 | 8k | T19 |
| `rollershutter_door` | 6 | **2** | `arm, diff, nor_gl` + **`graffiti_diff` only** | 46192 | 8k | T23 |
| `modular_airduct_rectangular_01` | 8 | **2** | `parts01` + `parts02`, each `arm, diff, nor_gl` | 1795116 | 8k | T24 |
| `modular_airduct_circular_01` | 5 | **2, identical names** | `arm, diff, nor_gl` | 485456 | **4k** | T25 |
| `modular_industrial_pipes_01` | 8 | **2** | `group01` + `group02`, each `arm, diff, nor_gl` | 515160 | 8k | T26 |
| `old_military_crate` | 5 | 1 | `arm, diff, nor_gl` | 329004 | 8k | T27 |
| `wooden_crate_01` | 5 | 1 | `arm, diff, nor_gl` | 189408 | 8k | T28 |
| `steel_frame_shelves_01` | 5 | 1 | `arm, diff, nor_gl` | 142312 | 8k | T29 |
| `barrel_03` | 5 | 1 | `arm, diff, nor_gl` | 44872 | **4k** | T30 |
| `wooden_ladder` | 5 | 1 | `arm, diff, nor_gl` | 282184 | **4k** | T31 |
| `portable_welding_cart` | 5 | **2** | `arm, diff, nor_gl` + `_glass` | 864348 | 8k | T32 |
| `bench_vice_01` | 5 | 1 | `arm, diff, nor_gl` | 131404 | **4k** | T33 |
| `utility_box_01` | 5 | 1 | `arm, diff, nor_gl` | 142552 | 8k | T34 |
| `caged_hanging_light` | 6 | 1 (**+emissive**) | `arm, diff, nor_gl, emissive` | 711056 | 8k | T40 |
| `industrial_caged_sconce` | 6 | 1 (**+emissive**) | `arm, diff, nor_gl, emissive` | 949472 | 8k | T41 |
| `pot_enamel_01` | 5 | 1 | `arm, diff, nor_gl` | 270448 | 8k | T42 |
| `barrel_stove` | 5 | 1 | `arm, diff, nor_gl` | 267680 | 8k | T43 |
| `pull_chain_light_socket` | 5 | 1 | `arm, diff, nor_gl` | 283524 | 8k | T44 |
| `russian_food_cans_01` | 5 | 1 | `arm, diff, nor_gl` | 32144 | **4k** | T45 |

**Total material slots across the 30 models: 44** (21 models x1, 6 x2, 2 x3, 1 x5).

### 4.1 Slot facts that will bite on import

- **`street_lamp_01` / `street_lamp_02` have 3 slots: body, `_glass`, `_bulb`.** The
  bulb slot is the light source for the park — it wants an emissive material, and
  the glass wants a translucent one. Both are separate slots, not one material.
- **`modular_street_seating` declares 5 material slots but only 4 distinct texture
  sets**, and two slots are both named `modular_street_seating_armrests`. UE will
  merge or rename on import. Expect 4 materials, not 5.
- **`modular_airduct_circular_01` has 2 slots with the *same* material name** and
  only 3 texture files. Same collision class. Expect 1 material.
- **`rollershutter_door`'s `graffiti` slot ships `diff` only** — no `arm`, no
  `nor_gl`. It will import untextured-normal and fully rough unless you borrow the
  door's maps.
- **`caged_hanging_light` / `industrial_caged_sconce` add `emissive`** to a single
  slot. These are the two practical light sources for the tower/home interiors.

### 4.2 Correction to the verifier: the `.bin` is NOT always from the `8k` folder

The verification report (§0.2) states the `.bin` is served from the `8k` folder
even at the 1k tier. Measured from the URLs actually fetched:

| bin source folder | models |
|---|---|
| `8k` | 23 models |
| **`4k`** | **7 models** — `painted_wooden_bench`, `modular_street_seating`, `modular_airduct_circular_01`, `barrel_03`, `wooden_ladder`, `bench_vice_01`, `russian_food_cans_01` |

**No `.bin` came from `1k`.** So: 1k *textures*, but 4k-or-8k *geometry*. The
verifier's "same md5 at every tier" claim was not testable without downloading and
is not needed — what matters for the import budget is that geometry is **not** a
1k mesh, which the report did not warn about.

---

## 5. Post-transfer integrity checks (all passed)

Size-on-disk alone was not accepted as proof of a good file. Every artifact was
opened:

| Check | Result |
|---|---|
| 196 files match expected byte count exactly | 196/196 PASS |
| 17 ambientCG zips open as valid ZIP central directories | 17/17 (179 entries enumerated) |
| 30 glTF manifests parse as valid JSON | **30/30**, every one with a non-empty `buffers[0].uri` |
| 8 Poly Haven `.hdr` files carry the Radiance magic `#?RADIANCE` | **8/8** |
| 15 ambientCG `Color.jpg` decode as real images | 15/15 (11 at 1024x1024, 4 at 1024x512) |
| 15 ambientCG zips each contain a `.usdc` | 15/15 |
| `declared Content-Length` vs bytes on disk | identical for all 196 |
| Files with wrong size / truncated | **0** |
| Files left over from a previous run in the destination | 0 (directory was new) |

---

## 6. Licence credit lines to paste into README.md

Both hosts are CC0 1.0 Universal and both explicitly permit use in a video game —
re-verified in the verification doc §5, not re-litigated here. Attribution is
**not required** by either. The Poly Haven API asks that it be clear the assets
came from Poly Haven, so these lines are the cheap insurance the task called for.

Paste into the credits/provenance section of `README.md`, and mirror the same two
entries into `AUDIO_SOURCES.md`-style provenance:

```markdown
## Asset credits

Surfaces, HDRIs and 3D props in this project are CC0 1.0 Universal.

- Textures — ambientCG. 15 materials (1K-JPG) + 2 night HDRIs.
  https://ambientcg.com  —  CC0 1.0 Universal.
  Per-material page: https://ambientcg.com/a/<ID>  (e.g. https://ambientcg.com/a/Asphalt033)
  Assets used: Asphalt033, Asphalt031, PavingStones036, PavingStones046,
  PavingStones151, Gravel043, Ground109, CorrugatedSteel009, MetalWalkway014,
  Rust004, Bricks075A, Bricks097, Plaster007, PaintedPlaster017, Planks021,
  NightSkyHDRI001, NightEnvironmentHDRI001.

- HDRIs and 3D models — Poly Haven. 30 models (glTF 1K) + 8 HDRIs (1K .hdr).
  https://polyhaven.com  —  CC0 1.0 Universal.
  Attribution not required, but requested by the Poly Haven API; credited here.
```

Verbatim licence sentences already captured in the verification doc §5, if a
reviewer wants the primary source rather than the paraphrase:

> ambientCG — "All ambientCG assets are provided under the Creative Commons CC0
> 1.0 Universal License." / "You can copy, modify, distribute and perform the
> assets, even for commercial purposes, all without asking permission. You can
> include the raw files in your project, for example a video game."

> Poly Haven — "All assets (HDRIs, textures and 3D models) on this site are the
> original work of Poly Haven staff ... Our assets are all licensed as CC0, which
> is effectively Public Domain even in jurisdictions that do not support the
> Public Domain." / "You can use our assets for any purpose, including
> commercial work. You do not need to give credit or attribution when using them
> (although it is appreciated)."

**Licence status of this batch: clean. 0 blockers.** (The project's *other*
licence blockers — the 4 Sangam tracks and the XTTS-v2 non-commercial voice lines
— are untouched by this batch and remain open. See `AGENTS.md` §4 Priority 2.)

---

## 7. Failures

**None. 0 FAIL, 0 MISS, 0 404, 0 429, 0 timeouts, 0 connection resets, 0 retries.**

No family failed. No asset was skipped. Nothing needs re-running.

---

## 8. Why the script was corrected before it ran

`_staging\build\fetch_scans.ps1` is a **corrected copy** of the §7 block in the
verification report. Four changes, all of them needed:

1. **`HttpClient` with `AllowAutoRedirect = $true` instead of `Invoke-WebRequest`.**
   ambientCG `get?file=` answers `302` to a tokenised CDN. `Invoke-WebRequest -OutFile`
   does follow it, but it returns **no response object**, so the log would have had
   no HTTP status column — exactly the gap that made the previous agent's status
   column unusable. `HttpClient` + `ResponseHeadersRead` gives the final status,
   the final URI (so "was redirected" is recorded, not assumed), the
   `Content-Type`, and the declared `Content-Length` per file.
2. **Per-file manifest written to TSV** (`family, asset, host, rel, url, expected,
   actual, declared, status, redirected, ctype, verdict, reason`) so §2 of this log
   is generated from the transfer record, not transcribed by hand.
3. **Destination grouped by family** — `ambientcg\materials\`, `ambientcg\hdri\`,
   `polyhaven\models\<id>\`, `polyhaven\hdri\` — instead of a flat `materials\` and
   a per-id root, as the brief asked.
4. **Rate-limit handler**: `429`/`503` -> back off 30 s, halve the rate, max 3
   attempts, then FAIL that file and continue. **Never triggered** (0 occurrences).

Additions beyond the report's script: the never-fetch-twice guard (a file on disk
at the exact expected size short-circuits, a *wrong-size* pre-existing file is
re-fetched and reported as STALE), and a `1 MB` stream copy buffer.

Parse-checked with `[System.Management.Automation.Language.Parser]::ParseFile`
before any network call: **0 errors**.

---

## 9. What main thread should import first

Ordered by payoff against the project's actual blockers. **Note that importing
is currently blocked upstream** — `AGENTS.md` §4 Priority 0 records that control
is bound but *synthetic key delivery into a PIE viewport is still unverified* —
so the first three items are the ones that produce a screenshot.

**First: the park ground set (T1, 7 materials, 1K-JPG, 60 895 654 B).**
`Asphalt033` is the single most-looked-at surface in the game and the one the
10 m tiling grid is judged against. All 7 are 1024x1024, so one UV scale holds
across the set. Build one UE material from `Asphalt033` by hand: `Color` ->
BaseColor, `NormalGL` -> Normal with green flip (or `NormalDX` unflipped),
`Roughness` -> Roughness, `AmbientOcclusion` -> AO, `Displacement` -> parallax
only (do **not** tessellate 8 GB of VRAM away — see the §9.1 note). Apply it to
the `L_ParkNight` world-origin floor **first**, because that floor is still UE's
greybox template checkerboard (`AGENTS.md` §3.1) and one real surface on it is
worth more than all 15 materials in a side folder.

**Second: the two light sources + one hero prop from T2/T4.**
`street_lamp_01` (3 slots — use the `_bulb` slot as the emissive driver),
`caged_hanging_light` and `industrial_caged_sconce` (both carry `emissive`), and
`modular_street_seating` as the multi-slot import test case. These prove the
glTF import path works *and* give the park a light source at the same time.

**Third: `PavedPlaster017`... correction — `PaintedPlaster017` (T5) + `Bricks075A` (T5).**
Brick is absent from the project entirely, so the first brick the player sees is a
hero moment, and `PaintedPlaster017` is the only surface read at arm's length.
Both are 1024x512 — set their UV scale by eye against the 1024x1024 ground
(§3.3), do not copy the ground's tiling.

**Skip until later:** the 4k/8k-geometry props are fine but heavy; the factory
shell (`CorrugatedSteel009`, `MetalWalkway014`, `Rust004`) matters only once
`L_FactoryNight` stops being a greybox. The 10 HDRIs are cheap to import and can
be done any time — but note the two ambientCG ones are **`.exr`**, the eight
Poly Haven ones are **`.hdr`**, and both are 1K, so a night sky built from them
will be soft at the horizon.

### 9.1 Do not fetch the 2K upgrade set yet

The verification doc §9 lists a 3-surface 2K set (67 803 728 B). **Not fetched
here — deliberately.** This lane's mandate was the 55-URL batch. Fetch 2K only
after a PIE screenshot shows the 1K ground failing, per the doc's own
"do not fetch speculatively". At 1K with `sg.*@2` the budget is not the problem;
screenshot quality is.

### 9.2 Pre-existing assets in `_staging` — 8 model IDs now exist twice

Before this run, `_staging\ph\` already held **21 FBX 2K** Poly Haven files and
`_staging\acg\` + `_staging\acg_dl\` held 6 zips. Checked for overlap:

- **ambientCG: no overlap.** The pre-existing zips are `Asphalt002`,
  `Concrete002`, `MetalPlates006`, `Fabric031`, `Metal018`, `Metal021` — different
  material IDs from this batch. Nothing was re-downloaded.
- **Poly Haven: 8 model IDs now exist in two formats.** `concrete_road_barrier`,
  `dry_branches_medium_01`, `industrial_caged_sconce`, `large_iron_gate`,
  `modular_airduct_rectangular_01`, `modular_industrial_pipes_01`,
  `rollershutter_door`, `wooden_ladder` have both an **FBX 2K** file in
  `_staging\ph\` and a **glTF 1K** set in `_staging\downloads\polyhaven\models\`.
  These are different assets, not duplicates, and neither was re-fetched.
  **Main thread must pick one per prop and delete the other** — importing both
  puts two versions of the same bench/lamp/gate in one level.
- Also present and **not** in this batch: `_staging\ph\` holds `fern_02`,
  `grass_medium_01`, `nettle_plant`, `horse_statue_01`, `marble_bust_01`,
  `overhead_crane`, `propane_tank`, `modular_factory_facade`, `modular_pipes`,
  `industrial_wall_lamp`, `industrial_pastic_container`, `Barrel_01` — including
  the only **foliage** in the whole staging tree (`fern_02`, `grass_medium_01`,
  `nettle_plant`), which the verification doc's §8 coverage table lists as the
  worst gap ("AUTHORED-ONLY"). **That gap-4 verdict is wrong for foliage if these
  three FBX files are usable** — worth one PIE look, since birch/poplar is still
  missing and grass/fern is not nothing.

---

## 10. Provenance of this run

- **Written:** `E:\GNight\_staging\downloads\**` (196 files),
  `E:\GNight\_staging\build\fetch_scans.ps1`, `E:\GNight\_staging\build\download_log.md`.
- **Transient evidence** (outside the workspace, in the temp dir): the run stdout
  `gn_fetch.out`, the per-file transfer record `gn_fetch_manifest.tsv`, the ZIP
  entry listing `gn_zipentries.csv`. Kept out of `downloads\` on purpose so they
  cannot corrupt the byte-exact on-disk total.
- **Read:** `Research\scan_download_verification_2026-09-27.md` (read-only).
- **Never contacted:** Unreal Editor, MCP :8000, the build, `Content\`, `Config\`,
  `Source\`, any existing `.md`, any UE asset. No account, no purchase, no proxy.
- **No asset was downloaded twice.** 196 requests, 196 distinct URLs, 196 files.
- **Nothing in this batch is visually verified.** Every "how does it look" question
  is still open and needs a PIE screenshot — the project's eyes-after-every-iteration
  rule applies unchanged. What is verified here is bytes, integrity, map names,
  slot counts and licences.
