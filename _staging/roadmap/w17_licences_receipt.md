# W17 — Licensing verdicts: Fab / Megascans / third-party sellers / ambientCG / Poly Haven

**Date:** 2026-12-08 · **Lane:** read-only web-research (revived after a provider 500; no research redone — this file writes up the transcript's evidence).
**Scope:** owner ruling context, `P2-12 "Fab/Megascans licenses unread"` (`docs/ROADMAP.md` §4 P2 row). Answers: (1) Fab Standard License current terms; (2) the 17 third-party sellers; (3) ambientCG CC0; (4) per-item verdicts with primary-source URL and fetch date.
**Local ground truth read:** `docs/topic/licensing-and-provenance.md`, `Research/megascans_asset_list.md` (§11, §13), `Research/ASSET_LICENSING_DECISION.md`, `_staging/build/download_log.md`, `_staging/build/INGEST.md`, `_staging/roadmap/owner_rulings_2026-12-08.md`, `docs/ROADMAP.md` §4.
**Writes:** this file only. No `Source/`, `Config/`, `Content/`, editor, UBT or MCP :8000 touched. No git operations. No credentials or tokens recorded.

---

## 0. Verdict summary (read this first)

| Class | Items | Verdict |
|---|---|---|
| **Shipped `Content/`** (672 `.uasset`, measured 2026-12-08 15:14) | ambientCG materials + HDRIs; Poly Haven models + HDRIs; own work; `antag_face_*` per owner ruling #4 | **SHIP-OK** — CC0 / own work; **0 attribution obligations**, **0 Fab assets**, **0 third-party-seller assets**, **0 DO-NOT-SHIP** |
| **Fab-era Megascans** (not shipped) | current free library, 2024 giveaway claims, 2025–26 paid purchases | **SHIP-OK** under the **Fab Standard License** |
| **Legacy Megascans** (Bridge/Quixel, not shipped) | Epic Content License + Megascans Addendum | **plan-dependent**; **DO-NOT-SHIP only for the §1(e) "Free Assets / no plan" case** (evaluation-only) |
| **Third-party sellers** (not shipped) | 17 from §11 item 3 | **3 re-verified today = Standard License** (LineKotsi, JamyzGenius, matousekfoto); **13 UNVERIFIED**; **1 adjacent CC BY 4.0** (Stone Material — not among the 17, not shipped) |
| **ambientCG** (shipped) | 17 asset IDs | **SHIP-OK** — CC0 1.0, no attribution |
| **Poly Haven** (shipped) | 38 models + 8 HDRIs from the batch, plus pre-existing FBX set | **SHIP-OK** — CC0, no attribution (credit appreciated) |

**The headline for P2-12:** *the Fab/Megascans question is not a blocker for what ships.* The shipped `Content/` tree contains **zero** Quixel/Megascans/Fab/third-party-seller assets — measured by filename census and a binary string sweep. The licence risk sits entirely in a **procurement list that was never used**. Separately, the Fab-era Megascans licence is now **read and unambiguous** (Fab Standard License: commercial distribution permitted, no attribution), so if a future art pass inserts Megascans, the licence is cleared; the only unresolved work is per-listing reads for the 13 unopened third-party sellers.

---

## 1. Fab Standard License — current terms (read 2026-12-08)

**Source:** `https://www.fab.com/eula` — fetched 2026-12-08, HTTP 200, English, server-rendered.
**Identity of the page:** Epic's own Fab-documents announcement (`https://forums.unrealengine.com/t/fab-document-updates-eula-fab-distribution-agreement-etc/2540618`, fetched 2026-12-08) states verbatim: *"Fab End User License Agreement (EULA) can be accessed here: https://www.fab.com/eula"*. `/eula` **is** the official Fab EULA location, not a sub-page.

### 1.1 Verbatim (fetched 2026-12-08; byte-identical to the 2026-09-25 reading in `Research/ASSET_LICENSING_DECISION.md` §2.1)

> *Note: This summary of license terms is for your convenience only and is not legally binding. Please be aware that the full text of the Fab EULA below explains the Fab Standard License and is what is binding legally.*
>
> **You may:**
> - Use the assets commercially or privately
> - Modify and adjust the assets in order to incorporate them into your Projects
> - **Commercially distribute your Projects with the Fab assets incorporated into it**
> - Use the assets with any compatible tools (usage is not limited to Unreal Engine)
> - Share the asset (directly, via a private repository or in the Project) with your collaborators that are working on the Project with you
>
> **You may not:**
> - Resell or redistribute the asset for free on a standalone basis or allow others to do the same
>
> **Additional notes:**
> - Both pricing tiers (Personal and Professional) grant you the same scope of rights. Reference-Only tier will only grant you access to the content in form of a referenced asset, not its source format
> - There is no need for upgrading from Personal to Professional tier if you cross the revenue threshold after the purchase
> - No warranties are given
> - **You are not required to give credit to the publisher you acquired the Fab asset from**
>
> ---
>
> **CC-BY (Creative Commons Attribution License)**
> The usage is governed by the terms of the Creative Commons license. You will find a summary [here](https://creativecommons.org/licenses/by/4.0/).

### 1.2 The four questions, answered from the text

| Question | Answer | Basis |
|---|---|---|
| May a **free** Fab asset ship in a **non-commercial game distributed to friends**? | **Yes.** | *"Use the assets commercially or privately"* + *"Commercially distribute your Projects with the Fab assets incorporated into it"* + *"Both pricing tiers (Personal and Professional) grant you the same scope of rights"*. Non-commercial friend distribution is strictly narrower than the commercial right granted. |
| Redistribution restrictions? | **Embedding in the Project is permitted; standalone redistribution is not.** | *"You may not: Resell or redistribute the asset for free on a standalone basis"*. Sharing with *"collaborators that are working on the Project"* (including via a private repository) is expressly permitted. |
| Attribution required? | **No** for the Standard License. **Yes** for a CC-BY listing. | *"You are not required to give credit to the publisher"*; the CC-BY section defers to the Creative Commons licence. |
| Does the Fab-era Megascans licence differ from the old Quixel/legacy one? | **Yes — materially.** | See §2: Fab-era = Standard License (no engine restriction, no revenue gate in the summary, no attribution); legacy = Epic Content License, plan-dependent, with a UE-Only tier and an evaluation-only "no plan" clause. |

### 1.3 ⚠ The binding-text gap is unchanged

`/eula` says *"the full text of the Fab EULA **below**"* and then **serves no full text below it**. The fetched document ends after the CC-BY paragraph. This reproduces the 2026-09-25 finding (`Research/ASSET_LICENSING_DECISION.md` §2.4) exactly. Epic points at `/eula` as the EULA; `/eula` serves only the summary. **The operative legal text has still been read by nobody.** Practical effect: the summary is unambiguous, but it is a summary. Recorded as **UNVERIFIED (full text)**, not as a blocker.

### 1.4 Live listing evidence, 2026-12-08

- Quixel Megascans seller page `https://www.fab.com/sellers/Quixel%20Megascans` — every listing on the first page reads **"From Free"**; product-type counts shown: 23K all / 9.4K 3D / 11K Material & Textures.
- One listing opened verbatim: `https://www.fab.com/listings/3e68aabe-a97a-4262-8e94-3ec143db5597` (**Industrial Miscellaneous Plank Bar Wood Weathered 04**, Quixel Megascans) — **`Free`**, **`License terms: Standard License`** (linked to `/eula`), `Allows usage with AI: Yes`, `Generated with AI: No`, published/last updated **November 24, 2026**.
- This confirms the Fab-era Megascans pair: **free + Fab Standard License**, live today.

### 1.5 Redistribution in this project's context — the one operational caveat

The game is distributed to friends as a compiled build: **clearly permitted** (*"Commercially distribute your Projects with the Fab assets incorporated into it"*).
The risky case is a **source repository containing the raw Fab asset files**. The EULA permits sharing with *"collaborators that are working on the Project"* via a private repository; a **public** repo is redistribution to anyone, which the standalone-redistribution clause forbids. Owner ruling #1 pushes checkpoints to `github.com/Ignat-hi/night-with-grandpa`. **Whether that repo is public is `UNVERIFIED`** — but it is moot today because no Fab asset is committed. If Megascans is ever imported, decide repo visibility **before** committing the raw assets; the compiled build is unaffected.

---

## 2. Megascans: Fab era vs legacy

### 2.1 Current status — the library is free again (November 2026)

**Source:** `https://quixel.com/news/update-megascans-are-going-free-again` — fetched 2026-12-08, HTTP 200. Post dated **November 5, 2026**. Verbatim:

> We're making the full Quixel Megascans library free on Fab. We've also updated the terms for all Quixel assets so you can now train AI models on Megascans and Megaplants.
>
> If you purchased Megascans or a Quixel Bundle on or after January 1, 2025, we'll refund your purchase to your Epic Account Balance. **You keep your license** and get the new AI rights.

Corroborated live by the seller page and the listing in §1.4 (all free, Standard License, AI: Yes). Note the project's 2026-09-25 document (`megascans_asset_list.md` §0.1) saw priced items (€5.21); that pricing no longer applies to the library as of 2026-11-05.

### 2.2 Fab-era Megascans licence = Fab Standard License

**Source:** Epic staff forum post, 11 Dec 2024, `https://forums.unrealengine.com/t/reminder-free-megascans-ends-soon/2203090` (fetched 2026-12-08). Verbatim:

> The Megascans library on Fab.com will no longer be free after December 31, 2024. We encourage you to claim all of these assets before the end of the year so that you can retain access to them, benefit from any updates to them, and keep using them in your projects beyond 2024. **The license that applies to these assets is the Fab Standard License.**

And from `https://forums.unrealengine.com/t/access-legacy-megascans-on-bridge-and-quixel-com/2142664` (Epic staff, 22 Nov 2024, fetched 2026-12-08):

> Claiming all the free Megascans on Fab gives you access to an updated and improved catalog of Megascans **under the Fab Standard License**.

### 2.3 Legacy (Bridge / Quixel.com) = Epic Content License, and it is plan-dependent

Same Nov 2024 post: *"Claimed assets are available under the **Epic Content License**"*; *"The license that applies to these assets is the Epic Content License"* (Dec 2024 post).

**Source:** `https://www.unrealengine.com/eula/content` — fetched 2026-12-08 via JS browser (plain HTTP was blocked by the tool's SSRF guard on a redirect). Key clauses, verbatim:

- §2 (grant): *"a non-exclusive, non-transferable, non-sublicensable license to privately use, reproduce, display, perform, and modify the Licensed Content"*.
- §3(a) (distribution): *"You may Distribute Licensed Content incorporated in object code format only as an inseparable part of a Project to end users"* … *"you may Distribute software applications (such as video games) that include Licensed Content to the general public, whether directly by you or through a distributor or publisher."*
- §4: source-format distribution only to *"employees, affiliates, and contractors who are utilizing the Licensed Content in good faith to develop a Project on your behalf."*
- §5(a): *"'UE-Only Content' means Licensed Content that is designated as only permitted for use in conjunction with Unreal Engine and Unreal Engine-based products"*.
- §5(c)(ii): may not *"sell, rent, lease, or transfer Licensed Content on a 'stand-alone basis'"*.
- §8(c): *"In order to access and download the Licensed Content, you must first set up an account with us"*.
- **Megascans Content Addendum:** *"Your right to use and share Megascans Content depends on what, if any, Megascans plan your account was enrolled in at the time you accessed the Licensed Content and whether you qualified for your Megascans plan at that time."*

The plan table, verbatim in substance:

| Plan | Rights | Verdict for this project |
|---|---|---|
| **Personal** | Used as any other Licensed Content; *"may not be distributed in source format to anyone else"*. Qualify: individual, personal non-commercial use, **or less than $100,000 USD annual gross revenue** | **SHIP-OK** (project is non-commercial, below cap) |
| **Indie** | Used and shared as any other Licensed Content; **<$2,000,000 USD/year**, not publisher-owned/controlled | **SHIP-OK** |
| **Unreal Engine plan** | **UE-Only Content** — only with Unreal Engine / UE-based products | **SHIP-OK** — this is a UE 5.9 game |
| **Educational** | *"may only be used for non-commercial, educational purposes"*; may not *"sell, license, or otherwise commercially use or exploit any Projects"* | Not applicable to this project; effectively **DO-NOT-SHIP** unless the acquirer is an educational institution |
| **Free Assets — no plan** | *"Megascans Content that you acquire from Epic under an account not enrolled in a Megascans plan may only be used for your internal evaluation purposes. Such Megascans Content may not be distributed to any party, either in source format or as part of a Project."* | **DO-NOT-SHIP** |

### 2.4 Status of assets acquired during free-giveaway periods

| Acquisition path | Licence at acquisition | Still usable? | Verdict |
|---|---|---|---|
| **Fab giveaway, launch → 2024-12-31** | Fab Standard License | Yes — *"retain access to them … keep using them in your projects beyond 2024"* (Epic, 11 Dec 2024) | **SHIP-OK** |
| **Fab 1500+ free starter set, from 2025-01-01** | Fab Standard License | Yes | **SHIP-OK** |
| **Fab paid purchase 2025-01-01 → 2026-11-05** | Fab Standard License | Yes; refund to Epic Account Balance on accepting latest terms; *"You keep your license"* (Quixel, 2026-11-05) | **SHIP-OK** |
| **Fab free again, from 2026-11-05** | Fab Standard License | Yes | **SHIP-OK** |
| **Legacy Bridge/Quixel claim, Nov–Dec 2024** | Epic Content License, plan at acquisition governs | Yes — *"continue to use after January 1, 2025"* | **plan-dependent** (§2.3); **no-plan = DO-NOT-SHIP** |

### 2.5 The pre-Epic Quixel EULA

The historical Quixel-drafted Megascans EULA (before Epic moved the library to the Epic Content License) was **not fetched** — no live copy found in this session. Epic's own posts name the Epic Content License as the legacy licence, and the legacy library is the only path it governs. Recorded as **UNVERIFIED**; nothing in the project depends on the pre-Epic text.

---

## 3. The 17 third-party sellers

### 3.1 Enumeration, and two ways the doc is stale/incomplete

The canonical 17 are the §11 item 3 list in `Research/megascans_asset_list.md`: **LineKotsi, JamyzGenius, Amstad Digital, Greenleaf Vision, 3DGardenPlants, Baso Assets, matousekfoto, SKRUNDA, EFX, Gilded 8, Krag Studio, SachinGames, SNAR1, Sousinho Games, commonspence, therendercode, Polyscape.**

Two corrections to how the list should be read:
1. **It is not a seller census.** §9 of the same file also names **Stone Material** (the CC BY 4.0 wallpaper), **Malovsky Store**, **Nimah**, **Francesco Coldesina**, **january 1ST**, **Nicholas 3D**, **AllQuad**, **plaggy**, **Lucapy studio**, and one unnamed floral-wallpaper seller. The "17" is the set whose licences were *entirely unknown*, not every seller in the plan.
2. **None of them is in the shipped Content.** Measured this session: 672 `.uasset` in `Content/` (re-measured 2026-12-08 15:14; the first draft's 669 was the AGENTS.md 2026-12-07 badge, not a count of today's tree); every mesh/material name resolves to ambientCG, Poly Haven, or own work; a `rg -a` sweep of the binaries for all 17 seller names plus "Quixel"/"Megascans" returned **0 matches**.

**The governing finding:** the licence is **per-listing, not per-seller** (established 2026-09-25 when `Vintage Floral Wallpaper`/Stone Material returned CC BY 4.0 among 23 Standard-License listings; re-confirmed today). A seller-level "licence family" therefore does not exist and must not be recorded as one.

### 3.2 Per-seller status (fetch dates explicit)

| # | Seller | Asset class in the plan | Licence family | Evidence / date | Verdict for a future insertion |
|---|---|---|---|---|---|
| 1 | **LineKotsi** | Modular Industrial Catwalk Kit [Free] | **Fab Standard License** | `fab.com/listings/a78ee253-9182-4c4a-8520-30ebd1433e9c` — re-read **2026-12-08**: `Free`, `License terms: Standard License` (also 2026-09-25) | **SHIP-OK** under Standard License; record listing URL + string |
| 2 | **JamyzGenius** | Floor Grate Small Pack [Free] | **Fab Standard License** | `fab.com/listings/873426e0-c1bf-47bc-99f6-6db1229d8a97` — re-read **2026-12-08**: `Free`, `License terms: Standard License` | **SHIP-OK** |
| 3 | **matousekfoto** | Broken asphalt road - free, photo-scan surfaces | **Fab Standard License** | `fab.com/listings/3e7209a9-d4eb-4a96-95e5-d924dc94f5a4` — re-read **2026-12-08**: `License terms: Standard License` (price `From free to ₸2,663.98`; free tier is Standard) | **SHIP-OK** |
| 4 | **Amstad Digital** | FREE Industrial-Stairs (Tower stairs, Must) | **UNVERIFIED** | not opened this session; not read 2026-09-25 either | **UNVERIFIED — read the listing's `License terms` before insertion** |
| 5 | **Greenleaf Vision** | Free Shrubs Pack (cover mechanic) | **UNVERIFIED** | not opened | **UNVERIFIED** |
| 6 | **3DGardenPlants** | Free Nanite Plants sample collection | **UNVERIFIED** | not opened | **UNVERIFIED** |
| 7 | **Baso Assets** | [FREE] Weathered Asphalt | **UNVERIFIED** | not opened | **UNVERIFIED** |
| 8 | **SKRUNDA** | photo-scan props/surfaces (manhole, planks, rubble) | **UNVERIFIED** | not opened | **UNVERIFIED** |
| 9 | **EFX** | Brick Wall Scan RAW, tree/office plant packs | **UNVERIFIED** | not opened | **UNVERIFIED** |
| 10 | **Gilded 8** | Old Planks | **UNVERIFIED** | not opened | **UNVERIFIED** |
| 11 | **Krag Studio** | Loose planks, Leather Books | **UNVERIFIED** | not opened | **UNVERIFIED** |
| 12 | **SachinGames** | Simple Wood Planks | **UNVERIFIED** | not opened | **UNVERIFIED** |
| 13 | **SNAR1** | Old Rusty Metal Locker (the only free "Hiding Spot") | **UNVERIFIED** | not opened | **UNVERIFIED** |
| 14 | **Sousinho Games** | Set of wood Planks / rusted metal sheets | **UNVERIFIED** | not opened | **UNVERIFIED** |
| 15 | **commonspence** | Wood Pallet | **UNVERIFIED** | not opened | **UNVERIFIED** |
| 16 | **therendercode** | Brick Stack | **UNVERIFIED** | not opened | **UNVERIFIED** |
| 17 | **Polyscape** | Gravel Ground – Realistic Scan | **UNVERIFIED** | not opened | **UNVERIFIED** |
| — | **Stone Material** *(outside the 17)* | Vintage Floral Wallpaper – 4K PBR Realistic | **CC BY 4.0** | `fab.com/listings/43255ed9-ee1d-4d0e-989e-86eb2ce37fba` — re-read **2026-12-08**: `Free`, `License terms: Creative Commons (CC-BY)` → `creativecommons.org/licenses/by/4.0/` | **SHIP-OK-WITH-ATTRIBUTION** (mandatory credit + licence link + changes note). **Not shipped** — the project uses ambientCG `Wallpaper002B/C` (CC0) instead |

Observed distribution across the 24 listings read in total (2026-09-25 + 2026-12-08): **23 Standard License, 1 CC BY 4.0** — a ~4% deviation rate. The remaining 13 sellers are unread, so expect roughly zero to one more variant among them, not a wholesale different regime.

### 3.3 What the project must record per listing (the compliant procedure)

For every listing actually inserted:
1. The exact **`License terms`** string as rendered (English locale — `Accept-Language: en-US`, otherwise Fab renders `"Стандартная лицензия"`).
2. The **listing URL**, seller name, asset title, and **fetch date**.
3. Acquisition mode (**free / paid**) and the Epic account used (the EULA's account requirement is per-user).
4. For anything that is **not** `Standard License`: the specific licence (e.g. CC BY 4.0), plus — for CC BY — creator name, licence URL, and a **"changes made"** statement (retopo/rescale/retexture are modifications under CC BY 4.0 §3(a)). The credit must land in the shipped credits UI, not only in a note.

---

## 4. ambientCG CC0 — confirmed live (and it is what ships)

**Source:** `https://docs.ambientcg.com/license/` — fetched 2026-12-08, HTTP 200. Verbatim:

> All ambientCG assets are provided under the **Creative Commons CC0 1.0 Universal License**. This applies to the downloadable asset files and the material preview renders shown for each asset on the site.
>
> - You can copy, modify, distribute and perform the assets, even for commercial purposes, all without asking permission.
> - **You can include the raw files in your project, for example a video game.**
>
> **Giving credit:** You don't need to give credit but I would of course appreciate it, if you did it anyways.

**Verdict: SHIP-OK (CC0 1.0), no attribution obligation.** Record source + asset ID for provenance (`https://ambientcg.com/a/<ID>`), and a courtesy credit is optional.

---

## 5. Poly Haven CC0 — confirmed live (corroborating, because Poly Haven is shipped too)

**Source:** `https://polyhaven.com/license` — fetched 2026-12-08, HTTP 200. Verbatim:

> All assets (HDRIs, textures and 3D models) on this site are the original work of Poly Haven staff, or artists who willingly and directly donate/sell their work to Poly Haven.
>
> Our assets are all licensed as CC0, which is effectively Public Domain even in jurisdictions that do not support the Public Domain.
>
> - **You can use our assets for any purpose**, including commercial work.
> - **You do not need to give credit** or attribution when using them (although it is appreciated).
> - **You can redistribute them**, share them around, include them when sharing your own work, or even in a product you sell.

**Verdict: SHIP-OK (CC0), no attribution obligation.** The project's `_staging/build/download_log.md` §6 already records the courtesy credit lines.

---

## 6. What the shipped `Content/` actually references — measured 2026-12-08

**Method:** `find Content -type f -name "*.uasset" | wc -l` = **672** (re-measured 2026-12-08 15:14; per-directory: Art 482 · Audio 78 · Audio_Lossy 61 · GN_Character 27 · GN_Debug 6 · GrandpaNight 7 · TempW35k 2 · TempW35m 1 · TempW35n 1 · TempW35p 1 · TempW35q 6 = 672; newest `.uasset` mtime 2026-12-08 14:13:13; the first draft's 669 was the AGENTS.md 2026-12-07 badge and does not reproduce — it is not a narrower scope, since excluding `TempW35*` gives 661); asset names read; `rg -a -l` sweep for `Quixel|Megascans|LineKotsi|JamyzGenius|matousekfoto|Stone Material|Amstad|Greenleaf|3DGardenPlants|Baso Assets|SKRUNDA|Gilded 8|Krag Studio|SachinGames|SNAR1|Sousinho|commonspence|therendercode|Polyscape` over `Content/` = **0 matches, exit 0**.

### 6.1 ambientCG IDs present (materials/textures)

`T_*.uasset` families: **Asphalt002, Asphalt033, Bricks097, Concrete002, CorrugatedSteel009, Fabric031, Gravel043, MetalPlates006, PaintedPlaster017, Planks021, Plaster007, Rust004, Tiles141, Wallpaper002B, Wallpaper002C** — plus own `T_GNCloth_*` / `T_GNMetal_*` (own work). Corresponding `M_*` materials: `M_Asphalt002`, `M_Concrete002(_Ground)`, `M_MetalPlates006`, `M_Home_Wallpaper002B/C`, etc.

**HDRIs** from the batch: `NightSkyHDRI001`, `NightEnvironmentHDRI001` (ambientCG, `.exr`).

### 6.2 Poly Haven IDs present (models)

`PH_*` and `SM_*__<model-id>` families resolve to Poly Haven IDs, including: `street_lamp_01`, `street_lamp_02`, `painted_wooden_bench`, `modular_street_seating`, `modular_chainlink_fence`, `dead_tree_trunk`, `dead_tree_trunk_02`, `dry_branches_medium_01`, `dead_quiver_branch_01`, `planter_box_01`, `boulder_01`, `rock_07`, `rock_09`, `rock_moss_set_01`, `moss_01`, `shrub_01`–`04`, `grass_bermuda_01`, `grass_medium_02`, `periwinkle_plant`, `weed_plant_02`, `fire_hydrant`, `metal_trash_can`, `water_manhole_cover`, `stone_01`, `wooden_picnic_table`, `outdoor_table_chair_set_01`, `quiver_tree_01`, `quiver_tree_02`, `island_tree_02`, `fir_sapling_b/c`, `bark_debris_01`, plus the pre-existing Poly Haven FBX set (`fern_02`, `grass_medium_01`, `nettle_plant`, `horse_statue_01`, `marble_bust_01`, `overhead_crane`, `propane_tank`, `modular_factory_facade`, `modular_fire_escape`, `modular_electricity_poles`, `modular_electric_cables`, `security_camera_01`, `power_box_01`, `industrial_wall_lamp`, `industrial_pastic_container`, `barrel_03`/`SM_Barrel_01`, …). The `SM_FacAAA_*` and `SM_Park_*` prefixes are the project's wrappers around those Poly Haven model IDs, recorded CC0 in `Research/scanned_props_sweep_2026-09-27.md` and `Research/asset_sources_wave_2026-09-30.md`.

**HDRIs** from the batch: 8 Poly Haven `.hdr` files (e.g. `cobblestone_street_night`, `kloofendal_overcast`, `overcast_industrial_courtyard`, `industrial_workshop_foundry`, `dresden_station_night`, `rogland_overcast`, `rogland_clear_night`, `urban_alley_01`).

### 6.3 Own work / other

- `SM_Carousel`, `SM_Gazebo`, `SM_Ground_Park_Geo`, `SM_ParkWall`, `SM_Factory*`, `SM_Home_*`, `SM_Tower_*`, `GN_Grandpa*`, `GN_Cloth`, `GN_Face`, `CA_GN_Cloak`, audio, cutscenes — own/generated (project record).
- `antag_face_4k`, `antag_eye_mask_4k` — **owner ruling #4 (2026-12-08): AI-generated**; ships as-is. Not a licence item; recorded because it used to be the project's top provenance blocker.

### 6.4 Verdict for the shipped tree

**Every shipped asset class is CC0 or own work. 0 attribution obligations, 0 Fab/Megascans assets, 0 third-party-seller assets, 0 DO-NOT-SHIP.** The download batch itself is byte-receipted: `_staging/build/download_log.md` — **55 assets / 196 files / 196 byte-exact / 0 FAIL**, all from ambientCG and Poly Haven.

---

## 7. Consolidated verdict table

| Item | Licence | Primary source URL | Fetched | Verdict |
|---|---|---|---|---|
| Fab Standard License (current terms) | Fab EULA summary | `https://www.fab.com/eula` | 2026-12-08 | **SHIP-OK** (commercial/private use, commercial distribution, no attribution; standalone resale/redistribution prohibited) |
| Fab EULA binding full text | — | same page (not served) | 2026-12-08 | **UNVERIFIED** — summary only; Epic names `/eula` as the EULA location |
| Fab-era Megascans (free 2026-11-05 →) | Fab Standard License | `https://quixel.com/news/update-megascans-are-going-free-again`; listing `.../3e68aabe-...` | 2026-12-08 | **SHIP-OK** |
| Megascans claimed in 2024 Fab giveaway | Fab Standard License | `https://forums.unrealengine.com/t/reminder-free-megascans-ends-soon/2203090` | 2026-12-08 | **SHIP-OK** (perpetual use beyond 2024) |
| Megascans paid 2025–26 (now refunded, licence kept) | Fab Standard License | same + `https://quixel.com/news/...` | 2026-12-08 | **SHIP-OK** |
| Legacy Megascans — Indie/Personal plan | Epic Content License + Megascans Addendum | `https://www.unrealengine.com/eula/content` | 2026-12-08 | **SHIP-OK** (within revenue caps; source-format sharing limited) |
| Legacy Megascans — Unreal Engine plan | Epic Content License, UE-Only Content | same | 2026-12-08 | **SHIP-OK** for a UE game |
| Legacy Megascans — no plan ("Free Assets") | Epic Content License Addendum §1(e) | same | 2026-12-08 | **DO-NOT-SHIP** — *"internal evaluation purposes … may not be distributed … as part of a Project"* |
| Legacy Megascans — educational plan | Epic Content License Addendum §1(d) | same | 2026-12-08 | Non-commercial educational only — not this project; treat as **DO-NOT-SHIP** for a game |
| LineKotsi — Modular Industrial Catwalk Kit [Free] | Standard License | `https://www.fab.com/listings/a78ee253-9182-4c4a-8520-30ebd1433e9c` | 2026-12-08 | **SHIP-OK** |
| JamyzGenius — Floor Grate Small Pack [Free] | Standard License | `https://www.fab.com/listings/873426e0-c1bf-47bc-99f6-6db1229d8a97` | 2026-12-08 | **SHIP-OK** |
| matousekfoto — Broken asphalt road - free | Standard License | `https://www.fab.com/listings/3e7209a9-d4eb-4a96-95e5-d924dc94f5a4` | 2026-12-08 | **SHIP-OK** |
| Stone Material — Vintage Floral Wallpaper | CC BY 4.0 | `https://www.fab.com/listings/43255ed9-ee1d-4d0e-989e-86eb2ce37fba`; `https://creativecommons.org/licenses/by/4.0/` | 2026-12-08 | **SHIP-OK-WITH-ATTRIBUTION** (credit + licence link + changes note); **not shipped** |
| 13 other third-party sellers | unknown | not opened | — | **UNVERIFIED** |
| ambientCG (materials + HDRIs, shipped) | CC0 1.0 | `https://docs.ambientcg.com/license/` | 2026-12-08 | **SHIP-OK**, no attribution |
| Poly Haven (models + HDRIs, shipped) | CC0 | `https://polyhaven.com/license` | 2026-12-08 | **SHIP-OK**, no attribution (credit appreciated) |

**Verdict counts:** SHIP-OK **13**; SHIP-OK-WITH-ATTRIBUTION **1** (not shipped); DO-NOT-SHIP **2** (both legacy-Megascans plan classes; 0 shipped assets); UNVERIFIED **14 rows** (13 sellers + binding full text; pre-Epic EULA and Megaplants listings are in §9).

---

## 8. What the project must record to comply

| Licence family | Record | Where | Attribution in game? |
|---|---|---|---|
| **Fab Standard License** | Listing URL · exact `License terms` string · seller · asset title · acquisition date · free/paid · Epic account | Provenance register (`README.md` credits section or `docs/topic/licensing-and-provenance.md` row) | **No** |
| **CC BY 4.0** | Creator · title · listing URL · licence URL · **changes made** statement | Credits UI **and** README | **Yes — mandatory** |
| **CC0 (ambientCG / Poly Haven)** | Source · asset ID · (licence URL optional) | README credits (already present for the 55-asset batch) | **No** (courtesy only) |
| **Epic Content License (legacy)** | Plan name at acquisition · acquisition date · proof of claim; **never insert a no-plan acquisition** | Provenance register | No |
| **Own / generated** | Tool + model + licence of the generator (e.g. ACE-Step MIT; VoxCPM2 still unverified) | `AUDIO_SOURCES.md` / provenance register | Per generator licence |

---

## 9. UNVERIFIED register

| # | Item | Why / what would close it |
|---|---|---|
| U1 | **Fab EULA binding full text** | `/eula` serves only the summary after saying the full text is "below". Epic names `/eula` as the EULA (June 2025 announcement). A logged-in human or Epic support could confirm whether a fuller text exists. |
| U2 | **13 third-party sellers** (Amstad Digital, Greenleaf Vision, 3DGardenPlants, Baso Assets, SKRUNDA, EFX, Gilded 8, Krag Studio, SachinGames, SNAR1, Sousinho Games, commonspence, therendercode, Polyscape — 13 after the 3 re-read today) | Open each listing, read `License terms`. None is in shipped Content. |
| U3 | **Quixel Megaplants listings** | Seller exists on Fab; no listing opened this session. Same Fab Standard License regime presumed, not verified. |
| U4 | **Pre-Epic Quixel Megascans EULA** | No live copy found; Epic's posts name the Epic Content License as the legacy licence. Nothing in the project depends on it. |
| U5 | **Fab EULA revision date** (project docs claim "2024-10-01") | The `/eula` page carries no visible date stamp; the summary is unchanged between 2026-09-25 and 2026-12-08. Do not re-quote the date. |
| U6 | **"Allows usage with AI" field semantics** | Per-listing values observed both `No` and `Yes` (Megascans now `Yes` after the Nov 2026 terms update). Fab's definition of the field was not found. A live restriction on assets, not on game shipping. |
| U7 | **Repository visibility** (`github.com/Ignat-hi/night-with-grandpa`) | Determines whether committing raw Fab assets would breach the standalone-redistribution clause. Moot while Content is CC0-only. |
| U8 | **Fab Transition FAQ URL** `https://support.fab.com/s/article/Fab-Transition-FAQs` | **404 on 2026-12-08** (both direct and browser fetch). Its quoted content is superseded by the Epic forum posts cited in §2.2/§2.3. Project docs (`megascans_asset_list.md` §13.2, `ASSET_LICENSING_DECISION.md` §8) cite it — stale. |
| U9 | **Whether any Epic account ever claimed free Megascans** | Not checked; no Fab asset is in `Content/`, so moot for shipping. |

---

## 10. Stale claims found in the project docs (reported, not edited — this lane owns no doc)

1. **`docs/topic/licensing-and-provenance.md` §2, Megascans row** — *"Fab Standard License (EULA 2024-10-01) … licence UNVERIFIED + violates the no-login rule"*. Now: **licence read and cleared** (Fab Standard License; legacy = Epic Content License, plan-dependent). "No-login" is a **project acquisition policy**, not a licence term — the licence itself permits distribution. The row should separate the two.
2. **Same file §1, third-party row** — *"17 sellers … entirely unknown"*. Now: **3 of 17 re-verified Standard License today**, 1 adjacent CC BY 4.0, 13 unread; **none shipped**. Recommend replacing "entirely unknown" with the per-seller table in §3.2.
3. **`Research/megascans_asset_list.md` §0.1** — priced Quixel items at €5.21 (true 2026-09-25). **Superseded 2026-11-05:** the full library is free again (Quixel news). Keep as history.
4. **`Research/megascans_asset_list.md` §13.2 / `ASSET_LICENSING_DECISION.md` §8** — Fab Transition FAQ URL now 404. Replace with the Epic forum post URLs in §2.
5. **`Research/megascans_asset_list.md` §13.4** — "~16 sellers unread": now 13 unread, 3 read today (plus Stone Material read 2026-09-25 and re-read today).

---

## 11. Sources fetched this session (all 2026-12-08)

| URL | Status | What it evidenced |
|---|---|---|
| `https://www.fab.com/eula` | 200 (text) | Fab Standard License summary, verbatim; CC-BY section; no full text served |
| `https://forums.unrealengine.com/t/fab-document-updates-eula-fab-distribution-agreement-etc/2540618` | 200 (browser) | Epic: "Fab EULA can be accessed here: https://www.fab.com/eula" |
| `https://quixel.com/news/update-megascans-are-going-free-again` | 200 | Dated 2026-11-05: full library free on Fab; AI-training terms; refunds; "You keep your license" |
| `https://forums.unrealengine.com/t/reminder-free-megascans-ends-soon/2203090` | 200 (browser) | Epic, 11 Dec 2024: Fab claims = Fab Standard License; legacy claims = Epic Content License |
| `https://forums.unrealengine.com/t/access-legacy-megascans-on-bridge-and-quixel-com/2142664` | 200 (browser) | Epic, 22 Nov 2024: claimed legacy assets usable after 2025-01-01; Fab vs legacy licence split |
| `https://www.unrealengine.com/eula/content` | 200 (browser; plain HTTP blocked by SSRF redirect guard) | Full Epic Content License + Megascans Content Addendum, incl. §1(e) evaluation-only clause |
| `https://www.fab.com/sellers/Quixel%20Megascans` | 200 (browser, `Accept-Language: en-US`) | Every listing "From Free" |
| `https://www.fab.com/listings/3e68aabe-a97a-4262-8e94-3ec143db5597` | 200 (browser) | Live Megascans listing: Free, `Standard License`, AI: Yes, published 2026-11-24 |
| `https://www.fab.com/listings/a78ee253-9182-4c4a-8520-30ebd1433e9c` | 200 (browser) | LineKotsi: Free, `Standard License` |
| `https://www.fab.com/listings/873426e0-c1bf-47bc-99f6-6db1229d8a97` | 200 (browser) | JamyzGenius: Free, `Standard License` |
| `https://www.fab.com/listings/3e7209a9-d4eb-4a96-95e5-d924dc94f5a4` | 200 (browser) | matousekfoto: `Standard License` (free tier) |
| `https://www.fab.com/listings/43255ed9-ee1d-4d0e-989e-86eb2ce37fba` | 200 (browser) | Stone Material: Free, `Creative Commons (CC-BY)` → CC BY 4.0 |
| `https://docs.ambientcg.com/license/` | 200 | CC0 1.0, verbatim; "You can include the raw files in your project, for example a video game"; credit not required |
| `https://polyhaven.com/license` | 200 | CC0; no attribution required; redistribution permitted |
| `https://creativecommons.org/licenses/by/4.0/` | 200 | Attribution deed: appropriate credit, licence link, indicate changes |
| `https://support.fab.com/s/article/Fab-Transition-FAQs` | **404** | Stale citation — recorded in U8 |

**Local receipts used:** `_staging/build/download_log.md` (55 assets / 196 files / 196 byte-exact, ambientCG + Poly Haven CC0), `Content/` census (672 `.uasset`, re-measured 2026-12-08 15:14; 0 Fab-seller strings via `rg -a`), `Research/evidence/park_census_2026-10-01.md:71` (trees = Poly Haven), `Research/scanned_props_sweep_2026-09-27.md` (Poly Haven CC0 model IDs), `docs/topic/licensing-and-provenance.md`, `Research/megascans_asset_list.md` §11/§13, `Research/ASSET_LICENSING_DECISION.md`.

---

*Written 2026-12-08. Every licence string above was read on a page fetched in this session; nothing is inferred from an asset name, seller, rating or a "Free" badge. Fetches were bounded; no download, no login, no purchase, no token copied.*
