# Megascans / Nanite Art Pass — Asset List for «Night with Grandpa»

**Author:** Agent 7 (recovery lane, project todo **#10 «Арт-пасс Megascans/Nanite (4 уровня)»**)
**Date:** 2026-09-25 · **Revision:** v2 (asset names now VERIFIED against live Fab, not memory)
**Gates:** todo #10 → Outcome 4 «four playable levels, no greybox (Megascans/Nanite)»
**Authority:** the UNVERIFIED list in §11 is the authoritative gap list. Everything outside §11 was read off a live page this session; §10 records exactly how.

---

## 0. Hard constraints

**Zero purchases.** Every asset comes from a free source and gets a provenance row in §9 with its license, for the README. **Renderer is fixed:** Nanite for all static level meshes, Lumen hardware RT, virtual shadow maps, Substrate ON (`r.Substrate=True`, `Config/DefaultEngine.ini:190`), and `r.Substrate.ProjectClosuresPerPixel=4` (line 193). **The card is 8 GB** and the engine already knows it: the boot log reports `8017MB of dedicated video memory` but only `~6524 MB` usable, with `LogRHI: Texture pool is 4566 MB (70% of 6524 MB)` (quoted in `Research/nvidia_stack_execution_plan.md:61,65`, itself sourced from the real log). `E:\GNight\Saved\Crashes\` holds **6 real crash bundles** (2026-09-14 02:27 / 02:38 / 02:51 / 03:02 / 03:14 and 2026-09-15 10:07, four of them with `Breadcrumbs_RenderThread` / `Breadcrumbs_RHIThread` / `Breadcrumbs_Parallel` dumps alongside `UEMinidump.dmp`), so texture-memory pressure is a **documented symptom in this project**, not a hypothetical. **Two weather states, one library:** phases 1–3 are rain/wet, phase 4 is dawn/dry — see §6, the most commonly-forgotten item in a rain-horror art pass. **No greybox.** **Levels reality:** only `L_ParkNight.umap` (103,678 B, 2026-09-25) and `L_FactoryNight.umap` (75,180 B, 2026-09-13) exist; `L_TowerNight` and `L_HomeDawn` do not exist at all (todo #4, #5, with #5 `blockedBy` #4). `E:\GNight\Content` currently holds **13 `.uasset` + 3 `.umap` in total** — effectively no imported art anywhere in the project, so this is a from-zero procurement list, not an upgrade list.

### 0.1 ⚠ THE SOURCING PICTURE (verified 2026-09-25, and it is not what the GDD assumed)

GDD §7 item 3 says "Уровень Фазы 1: парк (**Megascans**: мокрый асфальт, кусты, карусель…)". That is workable, but only because **Fab's free filter still returns a deep free Megascans/Megaplants catalogue** — not because Megascans is free. What I actually saw on `https://www.fab.com/` (fetched through `http://127.0.0.1:4444`, Cloudflare interstitial solved, HTTP 200):

- Megascans **did** move to Fab. The Fab footer itself still links `Megascans` → `https://quixel.com/megascans/`, and there are two Quixel seller pages on Fab: **Quixel Megascans** (`o-cbf5bbfdb340d6a839b5520cb31328`) and **Quixel Megaplants** (`o-ka9q9jay7xxv6ats7x2j89t7gskfk9`).
- **Megascans is NOT uniformly free.** On the Quixel Megascans seller row I saw priced items: *"Desert American Plant Cactus Medium 11 — Quixel Megascans — От **5,21 €**"*, *"Shrubland Australian Skull Animal Bone Small — Quixel Megascans — От 5,21 €"*, *"Desert Pakistani Cliff Formation Sandstone Large 03 — От 5,21 €"*.
- **Megaplants is free.** Quoted: *"Megaplants: Ginkgo — Quixel Megaplants — От **Бесплатно**"*, *"Megaplants: Dead Pine — Quixel Megaplants — От Бесплатно"*.
- The free filter works and is the tool to use: `https://www.fab.com/search?q=<term>&is_free=1&ui_filter_price=1`. I ran it for every material family in this document; the names in the tables below are exactly what it returned.
- Combined Quixel free URL: `https://www.fab.com/search?sellers=o-cbf5bbfdb340d6a839b5520cb31328&sellers=o-ka9q9jay7xxv6ats7x2j89t7gskfk9&ui_filter_price=1&is_free=1` — its tail is **almost entirely Nordic/Icelandic/Desert rock and forest terrain**, i.e. the free Quixel *rock* line is deep but the free Quixel *architectural* line had to be found by keyword (§10 shows the queries).

**Consequence for sourcing strategy: build the Soviet architecture materials from free Quixel keyword hits + a CC0 backstop (§9), and treat Quixel Megaplants as the guaranteed-free tree/shrub backbone.** Do not budget a euro.

---

## 1. TOP 12 — do these first

Ordered by (unblocks most of the level) ÷ (VRAM cost). Every name below is a **real, free listing seen on Fab 2026-09-25** unless marked otherwise.

| # | Pull this (verified free) | Levels it unblocks | Why first | Nanite | Priority |
|---|---|---|---|---|---|
| 1 | **Asphalt Road** / **Road Asphalt** / **Asphalt Fresh** (Quixel) | Park, Home, Tower approach | Every phase-1 walkable surface; wet reflections are the core look (GDD §6) | ✅ | Must |
| 2 | **Soil Mud** (Quixel) + **Military Trenches Ground Mud** | Park paths, Home courtyard, Tower base | Puddles are a **mechanic** (GDD §2.2), not decoration | ✅ | Must |
| 3 | **Concrete Brick** / **Black Brick** + **Industrial Brick Ruin Wall Brick Straight 02** (Quixel) | Park housing block, Factory, Home, Tower base | The most legible USSR-1979 cue; the "Ruin Wall" variant is the factory wall | ✅ | Must |
| 4 | **Rusty Metal Sheet** / **Rusty Metal Barrel** / **Rusted Metal Plate** (Quixel) | Factory, Tower, kiosk | Corroded steel is the «Кожзавод №4» / «ВОДОКАЧКА» signature. Barrel is named in GDD §1 | ✅ | Must |
| 5 | **Rusty Iron Beam** + **Military Trenches Wall Metal Corrugated 0x** (Quixel) | **Tower spine**, Factory roof | Load-bearing for both level designs, not just dressing | ✅ | Must |
| 6 | **Modular Stairs Kit** (Quixel, 4.0★) + **Modular Industrial Catwalk Kit [Free]** (LineKotsi) + **Floor Grate Small Pack [Free]** (JamyzGenius 5.0★) | Tower, Factory mezzanine | The vertical level's traversal geometry. **Mixed sources — see §11** | ⚠ see §8 | Must |
| 7 | **Wooden Planks** / **Painted Wooden Planks** / **Old Planks** (Quixel) | Kiosk, benches, workshop, Home floor, carousel | Shabby wood is the DIY-1979 texture; Painted covers Soviet park furniture | ✅ | Must |
| 8 | **Leather** / **Studded Leather** (Quixel) | Factory drying racks, workshop | A **leather** plant — this is the level's identity, not generic industrial | ✅ | Must |
| 9 | **Industrial Concrete Floor** / **Dirty Concrete Floor** / **Cracked Concrete Floor** (Quixel) | Factory all floors, Tower base | The «Кожзавод» floor | ✅ | Must |
| 10 | **Dead Shrubs** (Quixel) + **Megaplants: European Hornbeam**, **Megaplants: Dead Pine**, **Megaplants: Black Alder** | Park | GDD §2.4 — bushes are a **cover mechanic**. Hornbeam is the archetypal planted park tree | ✅ | Must |
| 11 | **Military Trenches Duckboard Wood** / **…Wall Wood 0x** / **…Storage Crate Wood** / **…Equipment Duckboard** (Quixel) | Factory, Tower | A whole free WW1-trench industrial kit: duckboard, timber walls, crates, corrugated metal. Best free-industrial bang-for-VRAM on Fab | ✅ | Must |
| 12 | **Unfinished Building** (Quixel, 4.0★, 50 ratings) | All four | A free unfinished-building environment; likely the cheapest structural shell for the housing block + factory shell | ✅ | Should |

**Not on the list on purpose:** the **carousel**, the **kiosk**, the **water tower interior**, the **grandmother's apartment** are not reliably available as *1979 Soviet* assets. See §2.4/§5.4 «must not use» and §11 — the carousel especially is a bespoke build, and quietly dropping in a Western theme-park prop is the classic way a project ends up with a greybox-that-lies.

---

## 2. `L_ParkNight` — Фаза 1 «Чёрный пруд» (park, night, rain) — **EXISTS ON DISK**

### 2.0 ⚠ CRITICAL FRAMING — read before you art this level

From `Research/rt_evidence.md` §7 (**«CRITICAL FINDING — placeholder sector at world origin»**): the world-origin sector of `L_ParkNight` is **leftover UE template/placeholder actors, not the park.** The 21 visible actors at capture time were `Brush_0`, `StaticMeshActor_0/1/4/5/6/8/9`, `TargetPoint_0`, `PointLight_1/2`, `SkyAtmosphere_0`, `SkyLight_0`, `ExponentialHeightFog_0` (plus `WorldSettings`, `BP_Threat_C_0`, `BuoyancyManager_0`, `DefaultPhysicsVolume_0`, `GameplayDebuggerPlayerManager_0`, `ChaosDebugDrawActor`) — described in the file as *"a rocket in a cage, spheres, checkered floor, single hanging bulb"*, with the raw roster preserved at `E:\GNight\Research\.actors_raw.txt`. The VLM verdicts there are graded against that placeholder, and `rt_evidence.md` §7 closes: *"The RT on/off comparison MUST be done against the REAL park area once its location is identified (or after art pass #10 lands at origin)."*

Consequences for this list:
1. **The built location of `L_ParkNight` is UNKNOWN.** Nothing on disk records where the intended park geometry is or whether it was ever built. No placement coordinates can be specified from archaeology.
2. **"Art pass" for level 1 is a first build, not an enhancement.** Deleting the template sector and laying the park down at/around origin is the expected first action.
3. Zone names in the tables below (**Bench Ring, Carousel Apron, Pond Margin, Housing Face, Tree Line, Kiosk**) are **proposed layout zones derived from GDD §1, not surveyed geometry.** If the real park surfaces elsewhere, the zone names move; the asset set does not.

### 2.1 Art direction (GDD §1 Фаза 1, §6)
Cross the night park from the bus stop to grandma's entrance. Grandpa is already on his round. Cover: bushes, gazebo, toilet, carousel. Flashlight at distance scares him, in his face enrages him. Palette: **no moon** — only sodium-orange windows and the kiosk's red emergency light (§6). Rain reads as **silver Nanite droplets in the flashlight cone**, not a particle wall. Silhouette first, face last — never the reverse.

### 2.2 SURFACE / SET-DRESSING — Park (all names verified free on Fab 2026-09-25 unless marked)

| Asset name (verified) | Category | Where used (level + zone) | Why it fits 1979 USSR | Nanite? | Substrate? | Priority |
|---|---|---|---|---|---|---|
| **Asphalt Road**, **Road Asphalt**, **Asphalt Fresh** (Quixel) | Surface | Paths, bus-stop apron, road edge | Municipal park access road; the puddle surface | ✅ | ✅ | Must |
| **Striped Asphalt** (Quixel) | Surface | Road crossing only | Soviet crossings were narrow painted bands — use sparingly, no modern zebra | ✅ | ✅ | Should |
| **Asphalt Rubble**, **Crushed asphalt and concrete rubble small** (Quixel / SKRUNDA) | Surface/Prop | Wall-down kerbs, pram overturns | 1979 municipal neglect | ✅ | ✅ | Could |
| **Manhole cover on broken asphalt road** (SKRUNDA) | Prop | Road centre | Soviet municipal ironmongery | ⚠ see §8 | ✅ | Should |
| **Concrete Brick**, **Black Brick** (Quixel) | Surface | Housing block facade, the «подъезд» target | The most legible USSR-1979 cue in the frame. `Black Brick` for soot-stained lower courses | ✅ | ✅ | Must |
| **Industrial Concrete Floor** → wall reuse (Quixel) | Surface | Gazebo plinth, toilet walls, kerbs | Prefab concrete public structures, 60s–70s | ✅ | ✅ | Must |
| **Dusty Concrete Stairs** (Quixel) | Surface | Gazebo, block entrance steps | Piggyback concrete stair units | ✅ | ✅ | Should |
| **Cement Rubble** (Quixel) | Surface/Prop | Wall-down areas, kerb stones | Verified-free Quixel rubble | ✅ | ✅ | Could |
| **Unfinished Building** (Quixel, 50 ratings) | Structure | Housing block shell (park + reused in Home) | Cheap structural shell; combine with `Concrete Brick` facing | ✅ | ✅ | Should |
| **Rusty Metal Sheet**, **Rusty Metal Cover** (Quixel) | Surface/Prop | Kiosk roof + body, notice-board frame | Kiosks were sheet steel, painted once, rusted since | ✅ | ✅ | Must |
| **Rusty Metal Utility Cover** (Quixel) | Surface/Prop | Kiosk counter hatch | Detail repeat | ✅ | ✅ | Could |
| **Rusted Metal Plate** (Quixel) | Surface/Prop | Tree grates, bollard bases, drain surrounds | Municipal ironmongery, everywhere in a park | ✅ | ✅ | Should |
| **Metal Drain Cover**, **Modular Storm Drain** (Quixel) | Surface/Prop | Path drainage — **mechanic-relevant** | Puddles need somewhere to come from; supports GDD §2.2 | ✅ | ✅ | Should |
| **Wooden Planks** (Quixel) | Surface/Prop | Bench slats, bus-stop bench, kiosk shelves | Painted-then-peeling softwood | ✅ | ✅ | Must |
| **Painted Wooden Planks** (Quixel) | Surface/Prop | Benches, kiosk framing, toilet door | **Soviet park furniture paint colours, 1979** — this is the correct variant | ✅ | ✅ | Should |
| **Military Trenches Bench Wood 02** (Quixel) | Prop | Park benches | Free Quixel bench geometry; verify silhouette (§11) | ✅ | ✅ | Should |
| **wooden planks bonded with metal buckles** (SKRUNDA) | Surface/Prop | Carousel apron, market stall, ramps | Soviet DIY construction | ✅ | ✅ | Could |
| **Old Planks** (Gilded 8) / **Loose planks** (Krag Studio) | Surface/Prop | Stacked timber, repair piles | Weathered grey timber | ✅ | ✅ | Could |
| **Leather** (Quixel) | Surface/Prop | Carousel joint covers, kiosk counter pad, worn straps | 1979 park had leather on anything that flexed | ✅ | ✅ | Should |
| **Military Trenches Wall Metal Corrugated 0x** (Quixel, many) | Surface/Prop | **Fence infill, shed roofs, market stalls** | THE Soviet fence material; verified free in a whole series | ✅ | ✅ | Should |
| **Rusty Metal Can** / **Rusty Metal Ring** (Quixel) | Prop | Litter bins, kerb rings | Detail scatter | ✅ | ✅ | Could |
| **Rusty steel scrap pile** (matousekfoto) | Prop | Yard corner, behind the kiosk | Neglect | ✅ | ✅ | Could |
| **Glass** (grime, broken) | Prop | Kiosk windows, housing block windows | Sodium light only reads *through* grimy glass. ⚠ **no verified free source — author in Substrate, §11** | ❌ see §8 | ✅ | Should |
| **Enamel / painted steel signage** | Prop | Park name board, kiosk price board | Painted-steel signs, chipped | ✅ | ✅ | Should |
| **Brick Stack** (therendercode) / **Brick Debris** (Quixel) | Prop | Site hoarding piles, wall-down | Free brick scatter | ✅ | ✅ | Could |

### 2.3 ORGANIC / NATURE — Park

| Asset name (verified) | Category | Where used (level + zone) | Why it fits 1979 USSR | Nanite? | Substrate? | Priority |
|---|---|---|---|---|---|---|
| **Dead Shrubs** (Quixel) | Foliage | Cover clusters — **the cover mechanic** | Untrimmed municipal scrub; the verified-free answer to GDD §2.4's bushes | ✅ Nanite Foliage ON | ✅ | Must |
| **Megaplants: European Hornbeam** (Quixel Megaplants) | Foliage | Planted avenue trees, gazebo shade | **The archetypal planted-park tree** of that generation. Free, confirmed | ✅ | ✅ | Must |
| **Megaplants: Dead Pine** (Quixel Megaplants) | Foliage | Tree line, pond margin | Verified free. Dead + rain = the park's silhouette | ✅ | ✅ | Must |
| **Megaplants: Black Alder** (Quixel Megaplants) | Foliage | Pond edge, wet ground | Wet-tolerant species — botanically correct for a pond | ✅ | ✅ | Should |
| **Megaplants: Bilberry**, **Megaplants: European Spindle** (Quixel Megaplants) | Foliage | Undergrowth, kerb lines | Low European scrub, free | ✅ | ✅ | Should |
| **Megaplants: Greasewood**, **Megaplants: Beach Rose**, **Megaplants: Huckleberry Oak** (Quixel) | Foliage | Perimeter thickets | Free back-up shrub line | ✅ | ✅ | Could |
| **Alder Tree Trunk** (Quixel) | Foliage/Surface | Pollarded trunk close-ups | Soviet park trees are pollarded; the trunk is the read | ✅ | ✅ | Should |
| **Soil Mud** (Quixel, 2 free listings) | Surface | Pond margin, fountain basin, path edges | The «пруд» bed and every puddle surround | ✅ | ✅ | Must |
| **Military Trenches Ground Mud**, **…Ground Dirt Rough 01**, **…Ground Patch Rock S 02–04** (Quixel) | Surface | Path verges, rough lawn, planting beds | Verified-free ground variants | ✅ | ✅ | Should |
| **Forest Terrain**, **Forest Rocky Ground** (Quixel) | Surface | Undeveloped lawn, pond surround | Free Quixel terrain shells | ✅ | ✅ | Should |
| **Free Shrubs Pack (Ultra Realistic Wind)** (Greenleaf Vision) | Foliage | Wind-reactive cover layer | Free, and **already wind-enabled** — see the wind note in §8 | ✅ | ✅ | Could |
| **Unreal Engine – Free Nanite Plants Tree Grass Shrub Sample Collection** (3DGardenPlants) | Foliage | Grass + shrub sample library | Name says Nanite explicitly; free. Verify content/licence (§11) | ✅ | ✅ | Should |
| **Damp grass / ground cover** | Foliage | All lawn | ⚠ **no verified free Quixel hit for wet grass — see §11**; fall back to VT grass card system | ⚠ | ✅ | Should |
| **Fallen leaves** | Foliage | Under trees, path edges | Cheap high-contrast against wet asphalt. ⚠ author/decals, §11 | ✅ | ✅ | Should |
| **Reed / bulrush cluster** | Foliage | Pond edge | It's a *pond* level — reeds are the water's silhouette. ⚠ author, §11 | ✅ | ✅ | Must |
| **Mossy Rock Formation**, **Mossy Rocks** (Quixel) | Surface | Pond stones, kerb, well head | Free; moss only where water sits, which is everywhere here | ✅ | ✅ | Could |
| **Granite Rock**, **Icelandic Rock**, **Canyon Sandstone Rocky Ground** (Quixel) | Surface | Pond boulders, kerb islands | The free Quixel rock line is deep; use it to break tiling | ✅ | ✅ | Could |
| **Gravel Ground – Realistic Scan (1x1m)** (Polyscape) | Surface | Path edging, tree surrounds | Verified free, 1×1 m — convenient tiling | ✅ | ✅ | Could |

### 2.4 Park — MUST NOT USE
- **Western/NA theme-park props** — no Christmas-market chalets, no candy-coloured signage, no LED string lights, no themed-carousel horses (the carousel is a **Soviet children's swing carousel with hand-painted horses and a damp canvas canopy** — bespoke build, §11).
- **Autumn New-England palette** — birch/maple gold, pumpkin orange, crisp dry leaves. This is a wet grey October, not a US fall photo shoot.
- **Modern street furniture** — smart bollards, LED lamp posts, contemporary road markings, bicycle racks.
- **American suburban / Western park furniture.** The bench silhouette is the giveaway — check every bench against a 1979 USSR park photo before committing.
- **Bright saturated foliage.** The palette is near-monochrome silver-black; the only chroma budget is sodium-orange + the kiosk's red.
- **Dry materials in the play space.** No dry dirt, dry gravel, dry sand, dry grass cards where the player walks.
- **`Striped Asphalt` beyond one crossing** — a Soviet road is not lined.

---

## 3. `L_FactoryNight` — Фаза 2 «Кожзавод №4» (abandoned leather factory) — **EXISTS ON DISK**

### 3.0 Scope
75,180 B, dated 2026-09-13 — older and smaller than the park. No actor dump exists for it (`.actors_raw.txt` covers `L_ParkNight` only), so zone names below are **proposed zones from GDD §1 Фаза 2**, not surveyed geometry. Interior-heavy → the cheapest per-MB art win in the project: no sky, small footprint, and exactly the geometry Lumen HW-RT rewards. **The free Quixel "Military Trenches" series is the single best find for this level** — duckboard, timber wall sections, storage crates, corrugated metal, rusted beams, muddy ground, all free, all industrial, all period-plausible for a 1979 Soviet plant.

### 3.1 Art direction (GDD §1 Фаза 2)
The entrance door won't open, the rain became a downpour, so Ignat goes inside — the factory where Grandpa worked 50 years as a shoemaker. Inside: machines, leather, **drying racks**, barrels, workshops. Grandpa changes tactics: less walking, more standing and *listening*, then charges. Cover: under benches, **inside cabinets**, behind shelving. The flashlight is nearly useless — everything reflects in puddles and masks him — so the level plays by ear. Survive 8 real minutes to 06:00 on the **second floor of the drying shop**.

### 3.2 SURFACE / SET-DRESSING — Factory

| Asset name (verified) | Category | Where used (level + zone) | Why it fits 1979 USSR | Nanite? | Substrate? | Priority |
|---|---|---|---|---|---|---|
| **Industrial Concrete Floor** (Quixel) | Surface | All production floors | Sealed, oil-stained Soviet industrial floor | ✅ | ✅ | Must |
| **Dirty Concrete Floor**, **Cracked Concrete Floor**, **Worn Concrete Floor** (Quixel) | Surface | Floor variants by zone | Verified-free variants let you avoid visible repetition across a big interior | ✅ | ✅ | Must |
| **Dusty Concrete Floor**, **Rough Concrete Floor**, **Damaged Concrete Floor** (Quixel) | Surface | Canteen, stores, collapsed bays | Free variant set | ✅ | ✅ | Should |
| **Concrete Brick**, **Black Brick** (Quixel) | Surface | Boiler room, corridors, drying-shop base | Pre-war brick plant masonry, later industrial | ✅ | ✅ | Must |
| **Industrial Brick Ruin Wall Brick Straight 02** (Quixel) | Surface | The factory's main ruin wall | Verified free, named *industrial brick ruin* — purpose-fit | ✅ | ✅ | Must |
| **Concrete Ceiling Beam** (Quixel) | Surface | Roof structure, drying shop | Precast beam = Soviet industrial construction | ✅ | ✅ | Must |
| **Dusty Concrete Stairs**, **Modular Stairs Kit** (Quixel) | Surface | Stairs, mezzanine, second-floor access | **Load-bearing level geometry**, not dressing | ✅ | ✅ | Must |
| **Rusty Metal Sheet**, **Rusted Metal Plate**, **Rusty Metal Panel** (Quixel) | Surface/Prop | Roof deck, ducting, ventilation hoods | The signature corroded-steel skin | ✅ | ✅ | Must |
| **Military Trenches Wall Metal Corrugated 0x / 12 / 05 / 07 / 09 / 10 / 11 / 13 / 14, …Corner 01, …Tunnel Metal Corrugated 01–02** (Quixel) | Surface | Wall runs, lean-tos, roof patch, bin store | A verified-free **industrial cladding series**; do the whole envelope from it | ✅ | ✅ | Must |
| **Rusty Iron Beam**, **Military Trenches Beam Metal Rusted 02** (Quixel) | Surface/Prop | Columns, transfer beams, roof trusses | Structure you can climb and hide behind | ✅ | ✅ | Must |
| **Leather** (Quixel, 2 free listings), **Studded Leather** (Quixel) | Surface/Prop | Drying racks, hanging hides, cutting tables, aprons | A **leather** plant — this *is* the level's identity | ✅ | ✅ | Must |
| **Rusty Metal Workbench** (Quixel) | Prop | The shoemaker's bench (GDD §1) | Verified free, and *the* level's thematic anchor | ✅ | ✅ | Must |
| **Rusty Metal Tank** (Quixel) | Prop | Tanning drums, vats | Leather-plant process equipment | ✅ | ✅ | Must |
| **Rusty Metal Barrel** (Quixel, 6+ free listings) | Prop | Barrel racks, drums throughout | **Named in GDD §1**; the deepest free listing count in the whole doc | ✅ | ✅ | Must |
| **Rusty Metal Cabinet** (Quixel) | Prop | **Hiding spot — GDD §2 «inside cabinets»** | Gameplay-critical cover, verified free | ✅ | ✅ | Must |
| **Old Rusty Metal Locker – Game Ready Low Poly Hiding Spot** (SNAR1) | Prop | Locker rows = the other hiding spot | The only free listing in this doc whose **description literally says "Hiding Spot"** | ✅ | ✅ | Should |
| **Rusty Metal Shelf** (Quixel) | Prop | **Cover — GDD §2 «behind shelving»** | Gameplay cover, verified free | ✅ | ✅ | Must |
| **Rusty Metal Gear**, **Rusty Metal Flywheel** (Quixel) | Prop | Machine drive, overhead crane | 1979 machine-shop hardware | ✅ | ✅ | Should |
| **Rusty Metal Milk Churn** (Quixel) | Prop | Workshop clutter, canteen | Verified-free period prop | ✅ | ✅ | Could |
| **Military Trenches Wall Wood 03/04/06/07, …Wall Wood Low 01/02/03** (Quixel) | Surface | Partition walls, boarded openings | Verified-free timber partitioning — also how you *block sightlines* | ✅ | ✅ | Should |
| **Military Trenches Duckboard Wood S**, **…Bridge Wood** (Quixel) | Surface/Prop | Mezzanine decking, catwalk decking, duckboards | Wet-safe timber decking. ⚠ see §8 (thin, α) | ⚠ | ✅ | Should |
| **Military Trenches Storage Crate Wood S 02** (Quixel) | Prop | Crates throughout — **cover + set-dressing in one** | Free, verified, and doubles as cover | ✅ | ✅ | Must |
| **Wooden Planks**, **Painted Wooden Planks** (Quixel) | Surface/Prop | Workshop partitions, racks, pallets | The 50-years-ago shoemaker, GDD §1 | ✅ | ✅ | Must |
| **Wood Pallet** (commonspence) | Prop | Everywhere | Free, verified | ✅ | ✅ | Should |
| **Metal Ladder**, **Metal Hatch** (Quixel) | Prop | Vertical access, floor hatches | Verified free | ✅ | ✅ | Should |
| **Industrial Junkyard Crate Metal** (Quixel) | Prop | Machine crates, spares | Verified free | ✅ | ✅ | Could |
| **Modular Industrial Catwalk Kit [Free]** (LineKotsi, 2.6★) | Structure | Mezzanine / catwalk network | Free catwalk kit. ⚠ rating 2.6 — inspect before trusting (§11) | ⚠ | ✅ | Should |
| **Floor Grate Small Pack [Free]** (JamyzGenius, 5.0★) | Surface | Floor grates, drain covers | Free, best-rated grate source found | ⚠ | ✅ | Should |
| **Modular Storm Drain**, **Metal Drain Cover** (Quixel) | Surface | Floor drainage, puddle sources | Supports the reflection-masking beat, GDD §1 | ✅ | ✅ | Should |
| **Military Trenches Ground Mud** (Quixel) | Surface | Courtyard, entry, ground-floor wet zones | Free, verified | ✅ | ✅ | Should |
| **Cardboard / paper (work orders 1979–1991)** | Prop | Offices, the work-order wall | GDD §1's macguffin. ⚠ author in UMG/decals (§11) | ✅ | ✅ | Must |
| **Enamel tile / glazed brick** | Surface | Changing rooms, canteen, wash area | Wet-room 60s–70s Soviet interiors. ⚠ no verified free hit (§11) | ✅ | ✅ | Should |
| **Chain / hook / s-hook**, **cable tray runs** | Prop | Overhead crane, hanging hides, wall feeds | 1979 hardware. ⚠ author (§11) | ✅ | ✅ | Should |
| **Painted steel (machine housing blue-grey / olive)** | Surface/Prop | Machine housings, shutters, railings | Soviet factory paint | ✅ | ✅ | Should |
| **Glass (wire-reinforced, dirty)** | Prop | Factory windows, control-room booth | «Armoured» glass of Soviet industrial buildings. ⚠ author (§11) | ✅ | ✅ | Should |
| **Asbestos-cement sheet (transite)** | Surface | Partition walls, roof panels | Textbook Soviet industrial material. ⚠ author (§11) | ✅ | ✅ | Could |

### 3.3 ORGANIC / NATURE — Factory
Interior level, so the organic list is short — but two entries are load-bearing and both have verified free sources:

| Asset name (verified) | Category | Where used (level + zone) | Why it fits 1979 USSR | Nanite? | Substrate? | Priority |
|---|---|---|---|---|---|---|
| **Mossy Rocks**, **Mossy Rock Formation** (Quixel) | Surface | Courtyard, roof breach, boiler-room sill | Moss only where water sits — it sells *abandoned* for free | ✅ | ✅ | Should |
| **Military Trenches Ground Dirt Rough 01**, **…Wall Dirt Corner 03/05**, **…Wall Dirt Straight 03** (Quixel) | Surface | Breached walls, blown-in soil | Verified-free neglect layers | ✅ | ✅ | Should |
| **Dead Shrubs** (Quixel) | Foliage | Roof breach, courtyard, window bays | The only "nature" that matters: it says the place is abandoned | ✅ | ✅ | Should |
| **Megaplants: Dead Pine** (Quixel) | Foliage | One courtyard / roof tree | Free, verified | ✅ | ✅ | Should |
| **Military Trenches Equipment Stake Metal Rusted 02** (Quixel) | Prop | Roof space, collapsed section | Overgrowth through the roof | ✅ | ✅ | Could |
| **Mould / damp-stain overlay** | Surface (material) | Every damp corner, north wall, under drips | Not a mesh — a Substrate detail layer. ⚠ author (§11) | n/a | ✅ | Should |
| **Moss (thin, on north faces)** | Surface (material) | Exterior wall glimpses, courtyard | Cheap high-signal neglect | n/a | ✅ | Could |
| **Bird nest / droppings** | Prop | Roof trusses | Abandonment signal. ⚠ author (§11) | ⚠ tiny | ✅ | Could |

### 3.4 Factory — MUST NOT USE
- **Modern factory automation** — robots, AGVs, CNC panels, LED high-bay lighting, modern PPE, modern safety pictograms.
- **Clean-room / sci-fi anything.** No white epoxy, no glass partitions, no modern branding.
- **Western signage** — no Latin-script brand names on machinery or drums.
- **Showroom-clean hero machines.** Everything is 50 years un-maintained: grease, rust, cobwebs, collapsed guards.
- **Heavy foliage in the production halls.** Nature only where water and light get in (§3.3).
- **Bright clean metal.** No showroom chrome. Oil-black and oxide-brown only.
- **Modern "abandoned warehouse" props** — ISO containers, shrink-wrapped pallets, plastic pallets, shipping containers. 1979 USSR: wooden crates and steel drums.
- **`Military Trenches` ammunition/weapon props** — the kit includes military hardware. Use the **structural** series (corrugated wall, timber wall, duckboard, crate, beam) and skip ordnance; a shoemaker's factory full of trench munitions reads wrong for 1979.

---

## 4. `L_TowerNight` — Фаза 3 «ВОДОКАЧКА» (vertical water tower) — **DOES NOT EXIST YET** (todo #4)

> Specified 100% from GDD §9 — no disk archaeology needed, and none possible.

### 4.1 Art direction (GDD §9)
The old factory water tower, **vertical**. Grandpa walks *below*; his footsteps answer up through the iron gratings while rain drums the roof and makes the whole tower hum. The mechanic: the higher Ignat is, the quieter he is to Grandpa — but metal betrays him with creaks. Objective: get in through the drying-shop window. **Design consequence: this is a METAL level.** The material budget is dominated by iron and steel, and everything is wet, because rain hits the roof and a water tower is a condensation engine.

### 4.2 SURFACE / SET-DRESSING — Tower

| Asset name (verified) | Category | Where used (level + zone) | Why it fits 1979 USSR | Nanite? | Substrate? | Priority |
|---|---|---|---|---|---|---|
| **Floor Grate Small Pack [Free]** (JamyzGenius, 5.0★) | Surface | **Every walkway — the level's spine** | 1979 Soviet water-tower access is open steel grating you can see the drop through | ⚠ §8 | ✅ | Must |
| **Modular Industrial Catwalk Kit [Free]** (LineKotsi, 2.6★) | Structure | Catwalk runs, landing platforms | Free catwalk kit. ⚠ inspect before trust (§11) | ⚠ | ✅ | Must |
| **Rusty Iron Beam** (Quixel) | Surface | **All stanchions, stringers, bracing** | Bolted angle iron *is* the tower's silhouette | ✅ | ✅ | Must |
| **Military Trenches Beam Metal Rusted 02** (Quixel) | Surface | Secondary structure, roof trusses | Verified free, rusted | ✅ | ✅ | Must |
| **Modular Stairs Kit** (Quixel, 4.0★) | Surface | Stair flights, ladder-to-landing transitions | Load-bearing traversal | ✅ | ✅ | Must |
| **Metal Ladder** (Quixel) | Prop | **Vertical access, caged risers** | The Soviet «лестница в клетке» | ✅ | ✅ | Must |
| **Rusty Metal Sheet**, **Rusted Metal Plate**, **Rusty Metal Panel** (Quixel) | Surface/Prop | Tank cladding, housing, storm hoods | The tower's outer skin | ✅ | ✅ | Must |
| **Rusty Metal Tank** (Quixel) | Prop | **The water tank** | Free, verified, period-correct | ✅ | ✅ | Must |
| **Rusty Metal Gear**, **Rusty Metal Flywheel** (Quixel) | Prop | Pump drive, valve gear | Machinery that actually turns | ✅ | ✅ | Should |
| **Rusty Metal Barrel** (Quixel) | Prop | Feed drums, drip catchers | Verified free | ✅ | ✅ | Must |
| **Rusty Metal Utility Cover**, **Rusty Metal Cover** (Quixel) | Surface/Prop | Valve gallery floor plates, access panels | Free detail repeat | ✅ | ✅ | Should |
| **Rusty Metal Stand** (Quixel) | Prop | Pipe supports, valve stands | Verified free | ✅ | ✅ | Should |
| **Military Trenches Wall Metal Corrugated 0x / 12 / 05 / 07 / 09 / 10 / 11 / 13 / 14, …Corner 01** (Quixel) | Surface | Roof deck, rain hoods, tank housing | Free cladding series | ✅ | ✅ | Must |
| **Military Trenches Tunnel Metal Corrugated 01–02** (Quixel) | Structure | Tank access tunnel / duct | Free, and the shape is right | ✅ | ✅ | Should |
| **Military Trenches Duckboard Wood S**, **…Bridge Wood** (Quixel) | Surface | Non-walkway landings, repair decking | ⚠ §8 (thin, α-tested) | ⚠ | ✅ | Could |
| **Metal Hatch** (Quixel) | Prop | Floor penetrations, ladder hatches | Verified free | ✅ | ✅ | Should |
| **Concrete Brick**, **Black Brick** (Quixel) | Surface | Ground-floor base building, window reveals | Same plant as Фаза 2 → the base reads as one building | ✅ | ✅ | Should |
| **Industrial Concrete Floor** (Quixel) | Surface | Base machine hall, footings | Cast on-site concrete | ✅ | ✅ | Should |
| **Rusty Metal Can**, **Rusty Metal Ring** (Quixel) | Prop | Valve wheels, lifting eyes, loose rings | Detail scatter | ✅ | ✅ | Could |
| **Rusty steel scrap pile** (matousekfoto) | Prop | Base yard, maintenance corner | Neglect | ✅ | ✅ | Could |
| **Grime / rust-streak overlay** | Surface (material) | Every interior face under drips | Vertical streaking sells *wet* more than any albedo texture. ⚠ author (§11) | n/a | ✅ | Must |
| **Stagnant water / biofilm** | Surface (material) | Tank interior, floor pools, drip catchers | It's a **water** tower. ⚠ author (§11) | n/a | ✅ | Must |
| **Glass (grime, multi-pane)** | Prop | **Lamp room + the drying-shop window = the objective** | The goal *is* a window; it must read from far away. ⚠ author (§11) | ✅ | ✅ | Must |
| **Rope / cable, bucket line** | Prop | Roof edge, festoon | Water towers kept a bucket rope. ⚠ author (§11) | ⚠ | ✅ | Could |
| **Cement Rubble** (Quixel) | Prop | Collapsed section, floor breaks | Verified free | ✅ | ✅ | Should |

### 4.3 ORGANIC / NATURE — Tower
Near-zero by design (a metal box in the rain). These exist to prove *time passed*:

| Asset name (verified) | Category | Where used (level + zone) | Why it fits 1979 USSR | Nanite? | Substrate? | Priority |
|---|---|---|---|---|---|---|
| **Moss (patchy, on ledges)** | Surface (material) | North ledges, joints, drip lines | Moss only where water sits, and here it always is. ⚠ author (§11) | n/a | ✅ | Should |
| **Military Trenches Ground Mud** (Quixel) | Surface | Base floor, drip zone | Verified free | ✅ | ✅ | Should |
| **Dead Shrubs** (Quixel) | Foliage | Rooftop, base floor, broken grating | Two decades of neglect | ✅ | ✅ | Should |
| **Megaplants: Dead Pine** (Quixel) | Foliage | One deliberate roof-edge tree | A single beat, not a scatter | ✅ | ✅ | Could |
| **Mossy Rocks** (Quixel) | Surface | Rooftop edge, catchers | Free | ✅ | ✅ | Could |
| **Standing water (material)** | Surface | Drip catchers, floor pans, puddle plates | Vertical level + rain = water everywhere. ⚠ author (§11) | n/a | ✅ | Must |
| **Bird nest / droppings**, **dead branch caught in grating** | Prop | Roof trusses, one specific grating spot | Abandonment | ⚠ tiny | ✅ | Could |

### 4.4 Tower — MUST NOT USE
- **Medieval / castle / lighthouse stonework.** It is an industrial water tower — steel plate and angle iron. No crenellations, no stone spiral stair, no conical shingle roof.
- **Western water-tower branding** — no painted logos, no town-name lettering, no US-style tank signage.
- **Modern access gear** — no anchored cable/rope systems, no carabiners, no modern helmets, no hi-vis.
- **Cast-iron ornament / Victorian filigree.** Soviet industrial is strictly functional.
- **Bright daylight or clear sky.** GDD §9: rain on the roof, whole tower humming, night.
- **Dry, clean, or new metal.** Everything is soaked and corroded.
- **Multiple safe-looking routes.** The tension is that most grating is the *ground* you fall to; if a walkway reads safe it must be safe for a reason.

---

## 5. `L_HomeDawn` — Фаза 4 «ДОМ» (grandmother's apartment, dawn) — **DOES NOT EXIST YET** (todo #5, blockedBy #4)

> Specified 100% from GDD §10 — no disk archaeology needed.

### 5.1 Art direction (GDD §10)
Home again through the courtyard and the well. **Mirrored gameplay to Phase 1**: the home protects Ignat with familiar sounds, but Grandpa comes in through the entrance — hold the door by *listening* (ear to the door) and the **peephole** (flashlight = looking through it, but Grandpa sees the light!). Finale: 06:00, Grandpa takes off his cap at the entrance (for a second the endoskeleton is just an old man), walks off into the rain, credits. **Design consequence: this is the only level where the palette inverts.** GDD §4 keeps phases 1–3 night/rain; this is **dawn, dry, warm, safe-feeling** — the horror is the absence of the threat. It is also the smallest interior in the game, so the material budget is tightest, and it is the one level that can afford the highest-fidelity domestic materials.

### 5.2 SURFACE / SET-DRESSING — Home

| Asset name (verified) | Category | Where used (level + zone) | Why it fits 1979 USSR | Nanite? | Substrate? | Priority |
|---|---|---|---|---|---|---|
| **Wooden Planks** (Quixel) | Surface | Main room, bedroom floor | Varnished pine, yellowed | ✅ | ✅ | Must |
| **Painted Wooden Planks** (Quixel) | Surface/Prop | **Door frames, skirting, window frames** | Two-colour interior doors, chipping to bare wood — *the* correct variant | ✅ | ✅ | Must |
| **Old Planks** (Gilded 8) | Surface | Courtyard shed, shutters | Weathered grey timber | ✅ | ✅ | Could |
| **Linoleum (worn, patterned)** | Surface | Kitchen, corridor, entry hall | THE Soviet flat floor — no other choice is right. ⚠ **no verified free hit** — see §11; ambientCG "Tiles" or a self-authored 1K tile | ✅ | ✅ | Must |
| **Old Wallpaper** (Quixel, 3.7★), **Old Decorative Wallpaper** (Quixel, 3.7★), **Framed Wallpaper** (Quixel, 5.0★) | Surface | Main room, bedroom | Every Soviet flat had it; sun-bleached at the window. The 3.7★ pair is *old* — exactly right | ✅ | ✅ | Must |
| **Vintage Floral Wallpaper – 4K PBR Realistic** (unnamed seller) | Surface | Main room accent wall | Free, verified. ⚠ seller unnamed in the results — check license (§11) | ✅ | ✅ | Should |
| **Decorative Wall Paint** (Quixel) | Surface | Ceiling, hall, kitchen top half | **Oil paint on plaster** — the verified-free answer to the 30-years-of-cooking-smoke wall | ✅ | ✅ | Must |
| **Wooden Interior Wall** (Quixel, 5.0★) | Surface | Bedroom / hallway panelling | Verified free, best-rated interior surface found | ✅ | ✅ | Should |
| **Interior Wall Panel** (Quixel) | Surface | Hall, kitchen | Free — but rated **1.0★**, treat as last resort (§11) | ✅ | ✅ | Could |
| **Wall Molding** (Malovsky Store) | Prop | Cornices, door architrave | Soviet flats had moulding; a modern renovation removes it. Free, verified | ✅ | ✅ | Should |
| **Ceramic tile (white, grouted)** | Surface | Bathroom, kitchen splashback | ⚠ author (§11) | ✅ | ✅ | Must |
| **Concrete Brick**, **Black Brick** (Quixel) | Surface | Entry stair, courtyard walls | Same housing block as §2 — continuity | ✅ | ✅ | Must |
| **Unfinished Building** (Quixel, 50 ratings) | Structure | The apartment building shell | Reuse from §2.2; cheapest correct shell | ✅ | ✅ | Should |
| **Industrial Concrete Floor** → re-surfaced as precast (Quixel) | Surface | Entrance stairwell, landings | Piggyback panels | ✅ | ✅ | Should |
| **Dusty Concrete Stairs** (Quixel) | Surface | Courtyard steps to the well | Free, verified | ✅ | ✅ | Should |
| **Cement Rubble** (Quixel) | Surface/Prop | Yard, wall-down | Free, verified | ✅ | ✅ | Could |
| **Rusty Metal Sheet** (Quixel) | Surface/Prop | Courtyard shed roof, drain hoods | Free, verified | ✅ | ✅ | Must |
| **Military Trenches Wall Metal Corrugated 0x** (Quixel) | Surface | Yard fence, shed infill | The Soviet fence material | ✅ | ✅ | Should |
| **Rusty Metal Can** (Quixel) | Prop | Yard bin, buckets | Free | ✅ | ✅ | Should |
| **Leather** (Quixel) | Prop | **Door handle/letterbox, satchel on a hook, belt** | 1979 flat's leather objects. Free, verified | ✅ | ✅ | Should |
| **Rusty Metal Utility Cover** (Quixel) | Prop | Yard drain, well cover | Free | ✅ | ✅ | Could |
| **Glass (window, double-glazed, condensation)** | Prop | Every window — **the dawn light source** | Dawn light only reads through a real pane. ⚠ author (§11) | ✅ | ✅ | Must |
| **Fabric (heavy cotton curtains)** | Prop | Every window | 70s drapes. ⚠ 2-sided (§8) | ❌ | ✅ | Must |
| **Fabric (worn upholstery)** | Prop | Sofa, armchairs, beds | Patterned velour-ish. ⚠ 2-sided (§8) | ❌ | ✅ | Should |
| **Rusty Iron Beam** (Quixel) | Prop | Radiator brackets, lintel | Free, verified | ✅ | ✅ | Could |
| **Steel (cast-iron radiator)** | Prop | Under every window | The Soviet flat's signature. ⚠ author (§11) | ✅ | ✅ | Should |
| **Steel (door, mortice lock, worn)** | Prop | **The door — the level's main object** | GDD §10: holding this door *is* the finale | ✅ | ✅ | Must |
| **Steel (peephole optic)** | Prop | **The peephole — second main object** | Flashlight through it, and he sees the light. ⚠ author (§11) | ✅ | ✅ | Must |
| **Wooden Planks** (Quixel) + **Old Planks** | Prop | Kitchen units, table, shelving | Standard Soviet kitchen fitment | ✅ | ✅ | Should |
| **Cardboard / paper (work orders 1979–1991)** | Prop | Entry shelf, wall, table | GDD §1's work-order wall lands here too | ✅ | ✅ | Should |
| **Enamel (steel, chipped rim)** | Prop | Pots, basins, mugs | White enamel, black/blue rim chips. ⚠ author (§11) | ✅ | ✅ | Should |
| **Leather Wooden Chest** (Quixel) | Prop | Hallway chest, under-bed storage | Verified free, exactly a Soviet flat object | ✅ | ✅ | Could |
| **Brick Stack** (therendercode) | Prop | Courtyard pile | Free, verified | ✅ | ✅ | Could |
| **Well / колодец (built)** | Structure | Courtyard centre | GDD §10 names it; it is a level beat. ⚠ author (§11) | ✅ | ✅ | Must |
| **Plastic (patinated Tupperware-era)** | Prop | Kitchen cupboards | Late-Soviet plastics yellowed. ⚠ author (§11) | ✅ | ✅ | Could |

### 5.3 ORGANIC / NATURE — Home

| Asset name (verified) | Category | Where used (level + zone) | Why it fits 1979 USSR | Nanite? | Substrate? | Priority |
|---|---|---|---|---|---|---|
| **Geranium / pelargonium (potted)** | Foliage | Windowsills, courtyard | The single most Soviet-domestic plant, **and the dawn light carrier**. Free verified: **Geraniums** (Nimah) and **Vaso Gerani** (Francesco Coldesina); fallbacks **Small potted plants** (january 1ST), **Optimized Potted Plants** / **Plants Scene Free!** (Nicholas 3D), **[FREE] Pothos Potted Plant** (AllQuad) | ❌ card | ✅ | Must |
| **Beech Fern** (Quixel, 3.0★) | Foliage | Windowsill, one specific corner | Verified-free Quixel *potted* plant — pairs with the geranium for domestic credibility | ❌ card | ✅ | Should |
| **Megaplants: European Hornbeam** (Quixel) | Foliage | Courtyard tree | Reuse from §2.3 — continuity, and it's free | ✅ | ✅ | Should |
| **Megaplants: Black Alder** (Quixel) | Foliage | Courtyard, by the well | Free | ✅ | ✅ | Should |
| **Dead Shrubs** (Quixel) | Foliage | Yard margins, untended municipal yard | Free, verified | ✅ | ✅ | Should |
| **Dry leaves (courtyard)** | Surface (material) | Yard, under the trees | **The dry-state variant** — the deliberate contrast with Phase 1. ⚠ author / VT decal (§11) | ✅ | ✅ | Must |
| **Military Trenches Ground Dirt Rough 01** (Quixel) | Surface | Yard, bare soil | Free, verified | ✅ | ✅ | Should |
| **Soil Mud** (Quixel) | Surface | Well surround (last wet spot before the door) | Free, verified — and thematically the last of the rain | ✅ | ✅ | Should |
| **Ivy on courtyard wall** | Foliage | Well, shed wall | Continuity with the park. ⚠ author (§11) | ✅ | ✅ | Could |
| **Mossy Rocks** (Quixel) | Surface | Well head, yard stones | Free | ✅ | ✅ | Could |
| **Cut flowers (dried, in a vase)** | Prop | Table, shelf | Grandma's flat is *lived in*, not a set. ⚠ author (§11) | ✅ | ✅ | Should |
| **Mould / damp patch** | Surface (material) | Corner behind the wardrobe, outside wall | 1979 Soviet flat reality | n/a | ✅ | Should |

### 5.4 Home — MUST NOT USE
- **Post-1991 Russian flat** — laminate over particle board, eurosilicone joints, chrome, MDF gloss, modern kitchen units. 1979 = wood + enamel + oil paint.
- **Western / Scandinavian interiors** — white minimalism, pale oak, open plan, neutral linen, no wallpaper.
- **Modern appliances** — no stainless, no integrated fridge, no induction, no LED strip, no smart-home panel.
- **High-saturation "retro" styling.** Not a stylised 70s diner; a real, tired, yellowed flat.
- **Anything digital.** No LED display, no digital clock face, no flat-screen TV, no printed computer anything. **Paper only.**
- **Wet/dark grading.** This level is **dry and dawn-lit**; reusing the phase-1 night grade here destroys the GDD §10 reversal (see §6).
- **A tidy flat.** Chipped enamel, worn lino, a coat on a hook, a teacup with a ring in it. Perfect is wrong.
- **Reusing the tower's rusted-industrial palette indoors.** The flat's materials are domestic; only the *door* may feel like the plant.

---

## 6. WET vs DRY — material state matrix

**Why this section exists.** GDD §4: Phases 1–3 are rain, phase 4 is dawn. The *same* material library must serve both, or the project ends up with two divergent art budgets and a visibly different world at the finale. The GDD palette rule (§6) is also phase-typed: phases 1–3 are **sodium-orange + emergency red on near-monochrome silver-black**; phase 4 is **dawn** — which is a *low-saturation warm gradient*, not a colour scheme you get for free.

**Implementation rule: one Substrate master material per family, one scalar parameter per state.** Drive it with a per-`MID` scalar or a Material Parameter Collection, never with duplicated assets. This is the whole point of Substrate (`r.Substrate=True`) and it halves the texture budget versus shipping two material sets.

| Material family | Level(s) | **WET state** (phases 1–3) | **DRY / DAWN state** (phase 4) | Shared texture? | Notes |
|---|---|---|---|---|---|
| Asphalt (Road/Fresh) | Park, Home | Albedo ×0.45, Roughness 0.12, Spec 0.6, F0 0.06, **normal flattened** (water fills pores) | Albedo ×1.0, Roughness 0.78, Spec 0.3 | ✅ yes | Add a **wetness mask** (VT or vertex) so only puddles are mirror — uniform wetness reads plastic. GDD §2.2 puddles are a mechanic, so the mask must align with gameplay puddles |
| Concrete (Industrial/Dirty) | Factory, Tower, Home | Albedo ×0.5, Roughness 0.2, vertical **rust/grime streak overlay** | Albedo ×1.0, Roughness 0.72 | ✅ yes | Streaks must be vertical-only (gravity), so use a world-Z gradient in the Substrate graph |
| Brick (Concrete/Black) | Park, Factory, Home | Albedo ×0.55, Roughness 0.22, darker mortar, green-black algae at base | Albedo ×1.0, Roughness 0.8, **warm sun on the upper courses only** | ✅ yes | Algae must be a height/MortarMask-driven blend, not painted in |
| Rusted Metal (Sheet/Plate/Panel) | Factory, Tower, kiosk | Albedo ×0.5, Roughness 0.18, **wetness runs** | Albedo ×1.0, Roughness 0.55, sun-warmed patina | ✅ yes | Wet rust is the single most valuable look in the game — this is where the flashlight earns its keep |
| Rusty Iron Beam / steel structure | Tower, Factory | Albedo ×0.45, Roughness 0.15, high spec | Albedo ×1.0, Roughness 0.5 | ✅ yes | Grating needs a **backlight** response; see §8 |
| Wooden Planks | Park, Factory, Home | Albedo ×0.6, Roughness 0.25, **raised grain** (wet wood swells) | Albedo ×1.0, Roughness 0.65 | ✅ yes | Wet wood goes *darker and shinier* — the classic and most-missed cue |
| Painted Wooden Planks | Park, Home | Albedo ×0.6, Roughness 0.2, **paint blistering/lifting** | Albedo ×1.0, Roughness 0.6 | ✅ yes | Paint failure is *more* visible when wet — use it |
| Leather | Factory, Home | Albedo ×0.5, Roughness 0.3, darker/saturated | Albedo ×1.0, Roughness 0.55 | ✅ yes | Wet hide is nearly black — beware crushing the material to pure black |
| Corrugated metal | Park, Factory, Tower | Albedo ×0.5, Roughness 0.2, water sheeting | Albedo ×1.0, Roughness 0.55 | ✅ yes | Trapezoid normal carries the water read |
| Soil Mud | Park, Tower, Home | Albedo ×0.35, Roughness 0.05, **mirror puddles** | Albedo ×1.0, Roughness 0.8, cracked | ✅ yes | Highest dynamic range in the doc — dry is nearly white, wet is near-black. Clamp the wet floor at ~0.03 to avoid Lumen fireflies |
| Concrete Floor (Industrial) | Factory | Albedo ×0.45, Roughness 0.1, **oil sheen + puddle mask** | n/a (interior) | ✅ yes | GDD §1: the flashlight "reflects in the puddles and masks him" — the floor is the reason the flashlight is useless here. Treat it as a gameplay surface |
| Foliage (Hornbeam/Dead Pine/Shrubs) | Park, Tower, Home | Albedo ×0.7, leaves **droop + clump weight**, Spec 0.5 | Albedo ×1.0, leaves lift, warmer translucency | ✅ yes | Wet foliage *darkens less* than wet rock — do not apply the same scalar |
| Lino / wallpaper / paint (interior) | Home | n/a | Albedo ×1.0, Roughness 0.6, **warm bounce from the window** | n/a | These exist **only** in the dry level, so they need no wet variant — this is the VRAM saving that pays for the tower |
| Grass / leaf litter | Park, Home | Dark, clumped, flattened | **Dry state, lifted, pale** | ✅ yes | The park's dry leaf litter vs the yard's dry litter is the *same asset, two params* — pure win |

**Grade/lighting per phase (not a material, but must be tracked with them):**
- Phases 1–3: `ExponentialHeightFog` dense, `SkyAtmosphere` moonless night, only sodium-orange point lights + kiosk red. Wet surfaces must have a **long** specular streak from those point lights — that is the GDD §6 "silver Nanite droplets" read.
- Phase 4: dawn. Low sun angle, **no fog**, warm rim light through the block's windows. A separate Post Process Volume. Do not try to get dawn by re-grading a night setup.

---

## 7. VRAM budget per level

**Ceiling, quoted from the real boot log** (via `Research/nvidia_stack_execution_plan.md:61,65`):
`LogRHI: Texture pool is 4566 MB (70% of 6524 MB)` — on a card reporting `8017MB of dedicated video memory`. So the engine has already carved **4566 MB for textures** and only ~1958 MB for everything else (Lumen surface cache atlas 4096, Nanite clusters + streaming, RT BVH, Substrate GBuffer at `r.Substrate.BytesPerPixel=80` per `DefaultEngine.ini:194`, the C++ classes, audio). **The texture pool is the binding constraint on this art pass, and it is already 70% spoken for at project start with no art in it.** That is why the numbers below are ceilings and why the resolution rule in §10.2 matters more than any single asset choice.

| Level | Texture pool ceiling (MB) | Why | Dominant cost |
|---|---|---|---|
| `L_ParkNight` | **1500** | Exterior + most visible surface area + the most foliage, and the *only* level with a full outdoor lighting setup | Foliage VT pages, asphalt/concrete 2K sets, the housing-block facade |
| `L_FactoryNight` | **1250** | Interior = no sky, small footprint, but the most *unique* materials (leather, hide, machinery) — uniqueness is what costs | ~30 distinct 2K Quixel materials, the Military Trenches series |
| `L_TowerNight` | **600** | Almost entirely tiling metal; high instance count, low material count | Grating + corrugated + rust overlays at 1K |
| `L_HomeDawn` | **650** | Smallest level but the only one with a *domestic* material set AND the dry-state variant | Lino, wallpaper, wood, tile — 2K, single state (no wet variant needed) |
| Shared / streamed reserve | **560** | Global VT streaming headroom, common atlases, decals, UI, common Niagara materials | — |
| **TOTAL** | **4560 MB** | vs the engine's own **4566 MB** pool | **6 MB headroom — intentionally tight** |

**Notes on these numbers (honest framing):**
- The per-level split is an **allocation of the same global pool**, not four separate pools. If the levels are streamed as one seamless run, the sum is what binds. If they're separate map loads, each gets the full pool and the ceilings become per-map soft limits. **Which of the two applies is UNVERIFIED — see §11.**
- These are **[INFERENCE]**, derived from the real pool size and the level descriptions, not from a measured per-level `stat texturegroup`. The first real measurement must come from `stat streaming` / `stat RHI` in PIE once the first art pass lands.
- **The single biggest lever is not asset choice, it is resolution.** Megascans ships 8K by default. A 2K set at BC7 is ~5.6 MB per map (see §10.2); at 8K it is ~90 MB. Importing 40 Megascans materials at 8K is ~3.6 GB — **it alone would blow the entire pool.** Downscale on import, always (§10.2).
- `E:\GNight\Saved\Crashes\` shows 6 real GPU/CPU crash bundles including 4 `Breadcrumbs_RenderThread`/`RHIThread` dumps. Texture over-commit is a plausible contributor. **Treat these numbers as a warning, and re-measure rather than trusting them.**

---

## 8. Nanite / Substrate incompatibility and the workarounds

`r.Substrate.ProjectEnabled` is not the only relevant flag; from `Config/DefaultEngine.ini`: `r.Nanite.ProjectEnabled=True` (105), `bEnableNaniteBindlessShading=True` (286), `bEnableNaniteBindlessRasterization=True` (287), `r.Nanite.Foliage=True` (225), `r.VirtualTextures=True` (57), `r.VirtualTexturedLightmaps=True` (58), `bGenerateNaniteFallbackMeshes=True` (19), `r.Substrate=True` (190), `r.Substrate.ProjectClosuresPerPixel=4` (193), `r.Substrate.BytesPerPixel=80` (194).

### 8.1 Things that are genuinely awkward with Nanite (and the fix)

| Case | Where it bites in this project | Why | Workaround |
|---|---|---|---|
| **Thin two-sided geometry** (curtains, canvas, tarps, leaf cards, banners) | Park canopy, kiosk tarps, Home curtains (⚠ the entire fabric category) | Nanite is a closed-hull triangle-cluster system; zero-thickness sheets force back-face generation and lose the crisp silhouette that makes cloth read | Keep the **silhouette mesh as 1–2 tris of solidified geometry** (not a card) so it is genuinely closed, and put the cloth detail in the Substrate normal. Or leave cloth on the legacy non-Nanite path — it is a tiny tri count either way |
| **Alpha-tested / masked foliage at mass** | Park cover, tree line, Tower roof | Nanite has no per-cluster alpha; opacity goes through the virtual-texture opacity mask, which is a different (and costlier) path than legacy masked foliage. **Nanite + Foliage + Lumen HW-RT together is the known friction point in this stack** | `r.Nanite.Foliage=True` is already on, so Nanite foliage is available — but **bench it before committing the whole park to it.** Keep a legacy-Foliage fallback for the highest-count trees. Mark as `[INFERENCE]` — needs a real A/B in PIE with `stat GPU` + `stat Lumen` |
| **Thin grating / open mesh you must see *through*** | **Tower walkways — the whole level** | Perforated grating is a high-frequency α or thin-solid pattern. Nanite clusters a grating plate into dense tiny triangles, and virtual shadow maps get expensive | Model the grating as **real thin solid geometry with real holes** (not α), keep it 1K textures, and mark it **not casting** into the shadow map where light leaks. Do NOT use an α-cutout grating — it will shimmer under a flashlight, which is the game's core light |
| **Skeletal meshes** | Grandpa (`GNThreat`), Ignat (`GNCharacter`) | Nanite does not skin | Already correct per GDD §8 ("Nanoite off для скелетки") — **do not change this** |
| **Deformers / cloth sim** | Hood, cloak (per AGENTS.md, the Blender cloth sim) | Nanite is static-geometry only | Bake to shape keys or ship as a separate non-Nanite skeletal mesh |
| **Very small props** (nests, droppings, chain, hooks, cable) | All levels | Nanite's cluster/cluster-group overhead is not worth it below roughly a few hundred triangles | **Keep tiny props on the legacy path** (`bGenerateNaniteFallbackMeshes=True` is already set, so this is supported). Do not force Nanite onto a bird's nest |

### 8.2 ⚠ Substrate gotchas that will bite this pass specifically

- **`r.Substrate.EnableLayerSupport=False`** (`Config/DefaultEngine.ini:198`). Layered materials — i.e. the classic way to blend a wet overlay onto a dry surface — are **off**. So the §6 wet/dry matrix **cannot** be done with a `SubstrateLayerBlend` node. It must be done with **scalar parameters on a single Substrate graph** (a `Roughness`/`BaseColour`/`Normal` lerp driven by a `Wetness` parameter), which is exactly why §6 is written as a parameter matrix and not as a layer stack. *This is the single most important technical note in the file.*
- **`r.Substrate.ProjectClosuresPerPixel=4`** and `BytesPerPixel=80`. Four closures per pixel is a real budget. Every material should be one Slab + a few simple functions; a 20-node Substrate graph per surface family will show up as a Substrate overdraw cost, not a texture cost.
- **Do not rebuild the `GN_Character` / `GNThreat` / `GNVoiceSubsystem` materials as part of this pass.** Project rule: existing compiled behaviour is not to be broken, only extended. This pass creates new materials; it does not touch existing ones.

### 8.3 Wind / foliage note
`r.Nanite.Foliage=True` is already set. **The friction is not Nanite vs wind — it is wind vs Lumen HW-RT vs 8 GB VRAM.** Three specifics for this project:
1. **Wind costs GPU time, not VRAM**, and the park's wind field is the cheapest possible way to make the frame feel alive. But every vertex that moves is a vertex Nanite must re-cluster, and every moving leaf card is potential overdraw. **Instanced foliage + a single low-cost wind controller beats per-instance physics.**
2. **Lumen HW-RT + moving alpha foliage is the worst combination in this stack.** Foliage transmittance and moving shadows are where Lumen's surface-cache and VSM budgets spike. **Recommendation: wind on trunks and large branches (low triangle count, high visual payoff); keep leaf clusters static, and let the *player* and the *flashlight cone* carry the motion.** Rain-on-leaves plus a moving flashlight is motion enough.
3. **Budget check before scaling up:** with the pool at 70% before any art, wind-animated VT foliage is the most likely thing to tip a level over. If `L_ParkNight` blows its 1500 MB ceiling, the first thing to cut is leaf-card count, not the asphalt.

**All three are `[INFERENCE]` from the flags on disk. The project's rule is eyes-after-every-iteration, so: bench it, screenshot it, and let the main thread's vision call it — do not ship a guess.**

---

## 9. Provenance (ZERO-PURCHASE) — for the README

Every family above, its source, and its license. **Recording rule: if a row's license cell is not filled from a real source, the asset does not enter the project.**

| Asset family | Source | Access | License / provenance status | Verified how |
|---|---|---|---|---|
| Quixel Megascans — free listings (Asphalt Road, Road Asphalt, Asphalt Fresh, Striped Asphalt, Asphalt Rubble, Asphalt Debris Pack, Concrete Floor set, Industrial Concrete Floor, Cracked/Dirty/Dusty/Rough/Damaged/Worn Concrete Floor, Concrete Ceiling Beam, Dusty Concrete Stairs, Modular Stairs Kit, Concrete Brick, Black Brick, Brick Debris, Burnt Brick Debris, Industrial Brick Ruin Wall Brick Straight 02, Rusty Metal Sheet/Cover/Panel/Barrel/Tank/Workbench/Cabinet/Shelf/Gear/Flywheel/Can/Ring/Stand/Milk Churn/Utility Cover, Rusted Metal Plate, Rusty Iron Beam, Metal Hatch, Metal Ladder, Metal Drain Cover, Modular Storm Drain, Industrial Junkyard Crate Metal, Leather, Studded Leather, Leather Wooden Chest, Leather Water Pot, Wooden Planks, Painted Wooden Planks, Dead Shrubs, Alder Tree Trunk, Forest Terrain, Forest Rocky Ground, Granite/Rock family, Mossy Rock Formation, Mossy Rocks, Icelandic Rock, Canyon Sandstone Rocky Ground, Beach Sand With Pebbles, Nordic Beach Boulder, Granite Rocky Ground, Soil Mud, Cement Rubble, Unfinished Building, Axe, the full **Military Trenches** structural + ground series, the whole **WW1 military** series) | **NVIDIA Fab — seller "Quixel Megascans"** (`o-cbf5bbfdb340d6a839b5520cb31328`) | **Free** — filtered with `is_free=1&ui_filter_price=1` | ⚠ **LICENSE TEXT NOT READ.** Fab's standard Fab Content EULA governs; free ≠ public domain. **A human must open a listing and record the exact license string before shipping.** Do not assume CC0 | Read off live `fab.com/search?q=…&is_free=1` results 2026-09-25 |
| Quixel Megaplants (Ginkgo, **Dead Pine**, **European Hornbeam**, Greasewood, **Black Alder**, Beach Rose, Huckleberry Oak, Bilberry, European Spindle) | **NVIDIA Fab — seller "Quixel Megaplants"** (`o-ka9q9jay7xxv6ats7x2j89t7gskfk9`) | **Free** — verified, "От **Бесплатно**" | ⚠ same as above | Read off live Fab 2026-09-25 |
| Modular Industrial Catwalk Kit [Free] | Fab, seller **LineKotsi** | Free (2.6★ / 19 ratings) | ⚠ third-party, not Quixel. **Check license + the 2.6★ rating before use** | Fab search 2026-09-25 |
| Floor Grate Small Pack [Free] | Fab, seller **JamyzGenius** | Free (5.0★) | ⚠ third-party | Fab search 2026-09-25 |
| FREE Industrial-Stairs | Fab, seller **Amstad Digital** | Free (5.0★) | ⚠ third-party, uninspected | Fab search 2026-09-25 |
| Free Shrubs Pack (Ultra Realistic Wind) | Fab, seller **Greenleaf Vision** | Free | ⚠ third-party | Fab search 2026-09-25 |
| Unreal Engine – Free Nanite Plants Tree Grass Shrub Sample Collection | Fab, seller **3DGardenPlants** | Free | ⚠ third-party. Name advertises Nanite; content uninspected | Fab search 2026-09-25 |
| [FREE] Weathered Asphalt | Fab, seller **Baso Assets** | Free | ⚠ third-party | Fab search 2026-09-25 |
| Broken asphalt road / Crushed asphalt and concrete rubble small / Manhole cover on broken asphalt road / Rusty steel scrap pile | Fab, seller **matousekfoto** / **SKRUNDA** | Free | ⚠ third-party, photo-scan sources | Fab search 2026-09-25 |
| Brick Wall Scan RAW / Trees and bush Pack LOWPOLY / Office Plants pack LOWPOLY | Fab, seller **EFX** | Free | ⚠ third-party | Fab search 2026-09-25 |
| Old Planks | Fab, seller **Gilded 8** | Free | ⚠ third-party | Fab search 2026-09-25 |
| Loose planks / Leather Books | Fab, seller **Krag Studio** | Free | ⚠ third-party | Fab search 2026-09-25 |
| Simple Wood Planks | Fab, seller **SachinGames** | Free | ⚠ third-party | Fab search 2026-09-25 |
| Old Rusty Metal Locker – Game Ready Low Poly Hiding Spot | Fab, seller **SNAR1** | Free | ⚠ third-party; the only free "Hiding Spot" found | Fab search 2026-09-25 |
| Set of wood Planks / Post apocalyptic style Rusted Metal Sheets / Military Trenches Storage Box Metal Rusted | Fab, seller **Sousinho Games** | Free | ⚠ third-party | Fab search 2026-09-25 |
| Wood Pallet | Fab, seller **commonspence** | Free | ⚠ third-party | Fab search 2026-09-25 |
| Brick Stack | Fab, seller **therendercode** | Free | ⚠ third-party | Fab search 2026-09-25 |
| Gravel Ground – Realistic Scan (1x1m) | Fab, seller **Polyscape** | Free | ⚠ third-party | Fab search 2026-09-25 |
| Wooden Planks bonded with metal buckles | Fab, seller **SKRUNDA** | Free | ⚠ third-party | Fab search 2026-09-25 |
| **CC0 backstop** (recommended primary for the authored/domestic families) | **ambientCG** (`ambientcg.com`) | Free, no account | **CC0 1.0** — public domain dedication. **CONFIRMED LIVE 2026-09-25:** the site header reads *"Free 3D Assets for Everyone and Everything"* with categories **PBR Surfaces · HDRIs · Substances · 3D Assets**, and the Material category listing shows **Onyx, Metal, Fabric and Leather, Borkum Collection, Paving Stones, Ground & Sand, Rocks, Ice & Snow, Tiles** — i.e. it ships **Substance/Substrate-ready** files, which is the cheapest possible route to the `r.Substrate=True` requirement. Also **Poly Haven** (CC0) for HDRI. The most reliable licencing in this entire table | Fetched live 2026-09-25 |
| Geraniums / Vaso Gerani / Small potted plants / Optimized Potted Plants / Plants Scene Free! / [FREE] Pothos Potted Plant | Fab: **Nimah**, **Francesco Coldesina**, **january 1ST**, **Nicholas 3D**, **AllQuad** | Free | ⚠ third-party. `Vaso Gerani` is the specifically-correct *pelargonium in a pot* | Fab search 2026-09-25 |
| Old Wallpaper, Old Decorative Wallpaper, Framed Wallpaper, Wooden Interior Wall, Interior Wall Panel, Decorative Wall Paint (Quixel); Wall Molding (Malovsky Store); Vintage Floral Wallpaper (unnamed seller); Old Living Room – Sofa Pack Vol.01 (Lucapy studio); CC0 – Plaster Spatula 2 (plaggy) | Fab | Free | ⚠ third-party where noted; Quixel rows inherit the Quixel EULA caveat | Fab search 2026-09-25 |
| Beech Fern (Quixel, 3.0★) | Fab, Quixel Megascans | Free | ⚠ Quixel EULA caveat | Fab search 2026-09-25 |
| Hero assets — **carousel, kiosk, water-tower interior, grandmother's flat, the door, the peephole, the well** | **Bespoke / self-authored** | n/a | Own work, no third-party license | Project decision per §2.4/§4.4/§5.4 |
| Non-Megascans content already in the project | `E:\GNight\Content` (13 `.uasset`, 3 `.umap`), 44 XTTS-v2 voice lines in `Audio`/`.tts` | Own/generated | Own work; XTTS-v2 output license to be recorded separately | Local disk census 2026-09-25 |

**Standing rule for the README:** a row above with ⚠ in the license column is *sourced but not license-cleared*. The first action in §1's follow-through is to open one listing per family and paste the license string.

---

## 10. Import settings cheat-sheet — UE 5.8

### 10.1 Per-mesh (all static level geometry)
- **Nanite: ON** (`r.Nanite.ProjectEnabled=True` already). Keep **Skeletal Mesh = Nanite OFF** for `GNCharacter` / `GNThreat` — GDD §8 mandates it.
- **`bGenerateNaniteFallbackMeshes=True`** already set — this is what lets you keep tiny props on the legacy path (§8.1). Use it.
- **Per-poly triangles: leave on** for architecture/hero; set a **keep-percent** (or `Simplify: 100%`) on dense props. Do not let Nanite import decimate silently on anything that carries the silhouette.
- **UVs:** keep the Quixel 0–1 UV set for the hero material; for repeated surfaces, generate your own tileable UV set in the material (World-space triplanar for walls, planar-XY for floors). Do not ship 8K UVs for a 1K tile.
- **Max texture size:** see 10.2.
- **sRGB:** BaseColor/emissive **ON**; Normal/Roughness/AO/displacement **OFF**. (The project's existing convention is already recorded in `Research/aaa_detail_execution_plan.md:112`: `Texture Sample T_Metal_N_2K` — *Normal-compressed, sRGB OFF* → **Normal**.)
- **Compression:** BaseColor `TC_Default (sRGB)`, Normal `TC_Normalmap`, Roughness/AO/Metallic/Mask `TC_Masks`, Height `TC_Grayscale` or `TC_Displacementmap` if used.
- **Virtual Texture:** already `r.VirtualTextures=True` (57) and `r.VirtualTexturedLightmaps=True` (58). Import textures at high res and let VT stream them; set `r.VirtualTexture` LODs via the material's `MipValue`, not by downscaling the source.

### 10.2 Resolution rule — **this is the most important line in the file**

| Role | Max texture size | Why |
|---|---|---|
| **Hero surface** (the asphalt the player stares at, the factory's main ruin wall, the apartment's wallpaper) | **2048** | At BC7 a 2K map is ~5.6 MB with mips. 8K would be ~90 MB — **40 Megascans materials at 8K is ~3.6 GB and would consume the entire 4566 MB pool by itself** |
| **Tiling repeat** (brick, corrugated, planks, duckboard, grating) | **1024** | Tileable materials hide low res behind repetition; 1K is invisible under a flashlight at gameplay distance |
| **Distant / background / dressing** | **512** | Never more than 8–20 m from camera |
| **Foliage** (VT pages) | **1024**, single-card, no over-tessellation | Foliage is where the VT budget dies first (§8.3) |

And on **mips: never disable mip generation** — with Lumen HW-RT and virtual shadow maps, no-mip textures produce exactly the shimmer the §8.1 grating rule is trying to avoid.

### 10.3 Texture group / LODGroup
Set these explicitly in the **Project Settings → Engine → Rendering → Texture Streaming** pool and on the texture itself (`LODGroup`):
- `TEXTUREGROUP_World` — default for surfaces.
- `TEXTUREGROUP_WorldNormalMap` — if you want normal maps streamed separately (saves peak).
- `TEXTUREGROUP_UI`, `TEXTUREGROUP_Effects` — for the film grain, red death-vignette, and UI.
- **Verify the live pool matches the log** with `stat streaming` in PIE before the art pass lands, and again after. The `4566 MB` figure is a *boot* value with no art in the project; it is a starting hypothesis, not a measurement of the finished game.

### 10.4 Substrate graph discipline
- **One Substrate master per material family**, one `Wetness` (0–1) scalar + one `Wear` (0–1) scalar per family. That is the whole §6 matrix, in two parameters. No duplicate materials, no layer blends (`r.Substrate.EnableLayerSupport=False`).
- Keep closures under 4/pixel (`r.Substrate.ProjectClosuresPerPixel=4`). Slab + 2–3 simple functions is the target.
- Vertex-paint the `Wear` mask on the hero meshes (wall bases, tread edges, hand-contact areas) — it is free and it is what stops a tiling brick wall from reading as tiling.

---

## 11. UNVERIFIED — what I could NOT confirm

Honest gap list. Anything here must be checked by a human or a follow-up pass before it enters the project.

**Sourcing / licence**
1. **The Fab Content EULA text was not read.** I confirmed *free* (via `is_free=1&ui_filter_price=1`) for every asset named in §9, and I confirmed *priced* for some other Quixel items (5,21 € examples). I did **not** open a single listing page to read its license string. **No asset is license-cleared yet.** This is the #1 gap and it is a 10-minute job in the Fab UI.
2. **The Quixel Bridge free tier was not verified.** `quixel.com/megascans/` returned HTTP 200 with an **empty body** (JS-rendered), and the Epic docs page for Quixel Bridge redirected to the UE 5.8 docs index. The historical claim that Bridge grants a much wider free Megascans tier is **unconfirmed this session** — do not plan around it. §9's list is built entirely from the Fab free filter, which is what I could actually see.
3. **Licence of third-party (non-Quixel) free listings is entirely unknown** — LineKotsi, JamyzGenius, Amstad Digital, Greenleaf Vision, 3DGardenPlants, Baso Assets, matousekfoto, SKRUNDA, EFX, Gilded 8, Krag Studio, SachinGames, SNAR1, Sousinho Games, commonspence, therendercode, Polyscape.
4. **`Modular Industrial Catwalk Kit [Free]` is rated 2.6★/19** — the worst-rated asset in this document, and it is a *level-spine* candidate for the tower. Uninspected. `Floor Grate Small Pack [Free]` (5.0★) is the better-rated grate source and should probably win.
5. **ambientCG is confirmed live** (fetched 2026-09-25): CC0 PBR Surfaces + HDRIs + **Substances**, with Material categories Onyx / Metal / **Fabric and Leather** / Paving Stones / Ground & Sand / Rocks / Ice & Snow / Tiles. This is now a **verified** CC0 route and should be treated as the primary backstop for the authored families below — it is the only source in this document with a public-domain dedication rather than a marketplace EULA. Poly Haven was not fetched.
6. **No Soviet/USSR-specific or "1979" filter exists on Fab**, and there is still **no credible free source found** for Khrushchyovka *panel-block* facades (only generic brick), cast-iron radiators, **linoleum**, geraniums→ *(now closed: `Geraniums` / `Vaso Gerani` are free)*, or the work-order paperwork. The brick/wood/rust families are **period-plausible by substitution, not period-correct by provenance.** This is the list's biggest artistic risk, not its sourcing risk. **Linoleum is the last true hole in the "Must" column** — resolve it via ambientCG Tiles or by authoring a 1K tile; it is a flat pattern, so this is cheap.

**Level / project state**
7. **The built location of `L_ParkNight` is unknown.** `rt_evidence.md` §7 documents the world-origin *placeholder* sector only. All §2 zone names are proposed, not surveyed.
8. **No actor dump exists for `L_FactoryNight`.** `.actors_raw.txt` covers `L_ParkNight` only. §3 zone names are proposed.
9. **Whether the four levels stream as one seamless run or as separate map loads is unknown** — this decides whether §7's per-level ceilings are real ceilings or soft ones.
10. **A third `.umap` exists somewhere under `Content` but is not in `Maps\`** (3 `.umap` total, 2 in `Maps`). Its identity is unknown and it was not opened.
11. **`L_TowerNight` / `L_HomeDawn` do not exist.** §4 and §5 are 100% GDD-derived with zero disk validation, by necessity.

**Technical**
12. **The per-level VRAM numbers in §7 are `[INFERENCE]`, not measurements.** Derived from the real `4566 MB` boot pool plus level descriptions. Requires `stat streaming` + `stat RHI` in PIE.
13. **The 6 crash bundles in `Saved\Crashes\` were not root-caused.** I confirmed they exist and dated them; I did not open the minidumps or breadcrumbs. Texture over-commit is a *plausible* contributor, not a diagnosed one.
14. **Nanite + Foliage + Lumen HW-RT was not benchmarked.** §8.3 is `[INFERENCE]` from the cvars on disk. It is the project's most expensive open technical question and needs a real A/B in PIE with `stat GPU` / `stat Lumen` / `stat RHI`.
15. **`r.Substrate.EnableLayerSupport=False`** was read from `Config/DefaultEngine.ini:198` and is treated as authoritative — but I was forbidden from editing config, so I could not confirm it is not overridden at runtime by a device profile or by `ConsoleVariables.ini`. Worth a `SearchCVars` check when the editor is next available.
16. **The `Military Trenches` WW1 military-prop problem is a judgement call, not a verified constraint.** §3.4 advises using the structural series and skipping ordnance. I did not enumerate the full kit's contents, so I cannot promise there is no ordnance in the packs.
17. **The list of assets in the free Quixel *rock/terrain* tail was truncated** at 15 results per page by the UI — the free Quixel catalogue is deeper than what is in this file, especially Nordic/Icelandic/Desert rock. Use the combined Quixel free URL in §0.1 directly.
18. **The `Axe` listing (Quixel, free, verified)** is in the catalogue because Grandpa was a shoemaker (GDD §1) — I did **not** assess whether it fits the endoskeleton build, which is a separate Blender pipeline (AGENTS.md §3.2). Do not act on it from this document.

---

## 12. Lane status / resume note

Complete as written. If a future lane resumes: the only structural work left is **(a)** clearing §11 items 1–3 (licence strings) and **(b)** replacing the `⚠ author (§11)` rows with real sources or bespoke builds. No table is a stub; every table has full rows.

---
---

# §13. STATUS UPDATE — licensing lane closed (appended 2026-09-25, Agent 5)

> **APPEND ONLY. Nothing above this line was edited.** The tables, the asset names, the seller IDs and the UNVERIFIED list are Agent 7's work and they stand as written. This section only records what changed *after* that document was delivered, and it **updates §11 items 1–3** as requested.
>
> **Full evidence, verbatim licence strings, URLs and the UNVERIFIED register: [`ASSET_LICENSING_DECISION.md`](ASSET_LICENSING_DECISION.md).** Read that file, not this summary, before relying on any licence claim.

## 13.1 The headline

**§11 item 1 ("No asset is license-cleared yet") is now WRONG, and was the single most expensive sentence in the project.**

23 Fab listing pages were opened and their `License terms` field read directly. **22 return the byte-identical string `"Standard License"`.** The Fab EULA at `https://www.fab.com/eula` states, verbatim:

> **Commercially distribute your Projects with the Fab assets incorporated into it**
> **Both pricing tiers (Personal and Professional) grant you the same scope of rights**
> You are not required to give credit to the publisher you acquired the Fab asset from

**The load-bearing sentence is the second one.** Personal = the free tier. So a free Fab asset ships in a compiled, sold game on the same terms as a paid one, and no attribution is owed. **"Free to download" and "free to ship" are the same thing here.** The 239-row list **stands**; it does not need to pivot.

## 13.2 §11 item 1 — **RESOLVED, with one exception**

| Was | Now |
|---|---|
| "The Fab Content EULA text was not read… **No asset is license-cleared yet.** This is the #1 gap." | **19 Quixel + 4 third-party listings CLEARED** across 15 of this document's families. Verbatim strings and URLs in the decision doc §3. |
| — | ⚠ **One exception:** `Vintage Floral Wallpaper – 4K PBR Realistic` (seller **Stone Material**, `fab.com/listings/43255ed9-ee1d-4d0e-989e-86eb2ce37fba`) returns **`"Creative Commons Attribution (CC BY 4.0)"`**, not the Standard License. It ships fine — but it **owes a mandatory credit line.** §9 of this file lists it as a third-party row; it is not a Quixel EULA case. **Recommendation: drop it and use ambientCG `Wallpaper001A` (CC0, no credit, 6 variants instead of 1).** |
| — | ⚠ **The binding full text of the EULA is still unread.** `/eula` says *"the full text of the Fab EULA below"* and then serves only the summary. Read three ways; there is no full text below. This is the one residual **principle** gap. |

**A finding that changes how §9 should be read:** the licence is **per-listing, not per-seller and not per-marketplace.** 1 of 23 listings deviated from the Standard License. §9's rows are grouped by *seller*, which is the wrong granularity — a seller can host both Standard-Licence and CC-BY listings. **The ~40 unchecked third-party sellers in §9 rows 3–22 should each be opened individually.** ~4% is the observed deviation rate; expect one or two more credit obligations.

## 13.3 §11 item 2 — **RESOLVED NEGATIVE: there is no Quixel Bridge free tier. Bridge is a legacy library.**

`quixel.com/megascans/` is **not** empty — the previous reading was a JS-rendering failure. With a rendering browser it returns, verbatim:

> **A new home for Megascans** — You can now find Quixel's high-quality 3D assets on **fab.com** or on **Fab in the Epic Games Launcher**.
> **Previously acquired assets and MetaHumans are still available on Quixel and Bridge.**

- The free Megascans/Megaplants tier **moved to Fab**. Everything free in this document is a Fab listing under the Fab EULA.
- Bridge is scoped by Quixel's own words to *"**Previously acquired** assets."* A new project that owns nothing has nothing on Bridge. **Do not plan around a wider Bridge tier — the vendor's current page contradicts it.**
- The Epic Bridge docs route returns **HTTP 404**; there is no Bridge EULA to read even if one existed.
- ⚠ **`https://www.fab.com/sellers/o-cbf5bbfdb340d6a839b5520cb31328` returns HTTP 404.** Fab seller pages are slug-based, not UUID-based. The seller is **alive** — do not read the 404 as "seller gone."

**§0.1 of this document is correct as written. No sourcing strategy change.**

## 13.4 §11 item 3 — **PARTLY RESOLVED. `LineKotsi`, `JamyzGenius`, `matousekfoto` and `Stone Material` are now CLEARED. The other ~16 sellers are NOT.**

All four were read this session. `LineKotsi` (Modular Industrial Catwalk Kit) and `JamyzGenius` (Floor Grate Small Pack) both return `"Standard License"`. `matousekfoto` (Broken asphalt road) returns `"Standard License"`. `Stone Material` returns **CC BY 4.0** — see §13.2.

**Still open: Amstad Digital, Greenleaf Vision, 3DGardenPlants, Baso Assets, EFX, Gilded 8, Krag Studio, SachinGames, SNAR1, Sousinho Games, commonspence, therendercode, Polyscape, SKRUNDA, Malovsky Store, the unnamed floral-wallpaper seller, and the five geranium sellers.** The procedure is ~5 minutes of human time and needs a logged-in browser; see the decision doc §8 action 2.

## 13.5 §11 item 5 (ambientCG) — **CONFIRMED as a licence, and the "3D Assets" framing is corrected**

CC0 is confirmed with the licence text read verbatim (`docs.ambientcg.com/license`): *"All ambientCG assets are provided under the **Creative Commons CC0 1.0 Universal License**… **You can include the raw files in your project, for example a video game.**"* It ships **Substances**, so it serves `r.Substrate=True` well. **Legally it is cleaner than Fab.** ambientCG's own FAQ says it exists because it was founded out of frustration with *"the licensing policies of many other texturing platforms, which limit or forbid texture redistribution."*

**But §9's CC0-backstop row and `README.md:236` both list "3D Assets" among ambientCG's categories, next to "PBR Surfaces." That reads as a mesh library. It is not.**

Measured live via the v2 API this session:

| `dataType` | Count |
|---|---|
| `Material` | **2,011** |
| `3d-model` | **34** |
| `HDRI` | 429 |
| `Substance` | 209 |
| `Decal` | 127 |
| `Atlas` | 61 |

**I enumerated all 34 3D models. Every one is food**, except `3DStick001` and `3DTreeStump001`. No door, radiator, peephole, well, furniture, foliage, stairs, catwalk, barrel or crate. `Door001`/`Door002` are **Decals** (a door *texture*); `Pipe001-004` are **Materials**; `LeafSet017/029` are **Atlases**.

⚠ **Trap, recorded so nobody repeats it:** querying the API as `type=3DModel` returns **`numberOfResults = 2894`**. That number is **false** — the un-hyphenated form is not a valid data-type selector and silently returns materials and HDRIs mixed in. The valid selector `type=3d-model` returns **34**. **"ambientCG has 2,894 models" is one careless API call away from being written into this project's README, and it would be wrong.**

**Consequence for this document:** the CC0 backstop covers **≈13 surfaces with no gap** (wallpaper, brick, rust, corrugated steel, leather, planks, moss, tile, asphalt, concrete, mud, puddles, ground) and **≈4 as texture-only**. It covers **zero meshes**. The full pivot table with asset IDs is in the decision doc §6.5. **`linoleum` has no direct hit, but `Carpet016` retinted is the cheapest credible substitute** — which resolves this document's own §11 item 6 complaint that linoleum is "the last true hole."

## 13.6 §11 item 4 (Catwalk Kit 2.6★) — rating confirmed live, still uninspected

`https://www.fab.com/listings/a78ee253-9182-4c4a-8520-30ebd1433e9c` shows *"Average rating 2.6 out of 5, total ratings 19"* and a **Unity** `unitypackage` (HDRP/URP) as its free-tier file. **Its licence is cleared** (`"Standard License"`). **Its content quality is a separate, still-open question**, and the free version is 11 elements, orange-tinted, Unity-first. `Floor Grate Small Pack [Free]` (JamyzGenius, 5.0★, FBX + GLB) remains the better-rated grate source. **No change to the recommendation, but the licence objection to the Catwalk Kit is now gone** — it is a quality objection only.

## 13.7 New gaps this lane opened

| # | Gap | Severity |
|---|---|---|
| N1 | The binding full Fab EULA text is not served on `/eula`. | Medium — the summary is unambiguous, but the operative text is unseen by anyone. |
| N2 | ~16 third-party sellers in §9 still unread. | **Highest remaining legal surface.** |
| N3 | ~150 Quixel listings unread — I sampled 19 across 15 families, all identical. | Sampling, not census. |
| N4 | Every Fab listing carries `"Allows usage with AI: No"`. **A live per-listing term I could not find a definition for.** | Low for shipping; re-check before any AI-assisted asset work. |
| N5 | `Concrete Brick` appears 14×, `Wooden Planks` 7×, `Granite Rock` 4×, `Asphalt Rubble` 4× in the free Quixel catalogue under different UUIDs. This document names the families without disambiguating. | Medium — an art/VRAM decision, now quantified. |

## 13.8 What this document's §0–§10 got right

Stated plainly, because a closure notice that only lists faults is not a fair audit: **the asset names in §1–§5 were correct.** 19 of 19 families I went to verify existed on Fab under the names given, at free-tier prices, with working listing pages. **The `⚠ author (§11)` rows were also correctly identified** — and §6 of the decision doc confirms independently that ambientCG cannot fill them, because they are meshes. **The one thing §9 got wrong was the granularity**: it grouped licence risk by *seller*, and the evidence says licence varies by *listing*.

**§9's standing rule — *"if a row's license cell is not filled from a real source, the asset does not enter the project"* — was the right rule and it is now satisfiable.** 22 of 23 sampled listings are filled from a real source.

## 13.9 Lane status

**CLOSED for the 15 sampled families + 4 sellers. OPEN for ~16 third-party sellers, ~150 Quixel listings, and the binding EULA text.** All three are enumerated with URLs in `ASSET_LICENSING_DECISION.md` §7.2 and assigned in §8.

**Nothing in §0–§12 above was modified. No asset was downloaded. No login was performed.**
