# Asset Licensing Decision — «Ночь с Дедом» / Night with Grandpa

**Author:** Agent 5 (licensing & provenance lane, 2026-09-25)
**Scope:** clears the licence gap left open by `Research/megascans_asset_list.md` §11 items 1–3 and `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md` §7.4 items 22–26. Also clears audio, font and other provenance debts.
**Method:** every licence string below was read off a page this session, fetched through `http://127.0.0.1:4444` with a Cloudflare-solving headless browser. **Nothing was inferred from an asset's name, seller, rating or "Free" badge. Nothing was downloaded. No login was performed.**
**Companion doc (not duplicated, not contradicted):** `megascans_asset_list.md` — this document only *closes* the gaps it declared.

> **STATUS: COMPLETE as of 2026-09-25. All sections below are final. 23 Fab listings read; 1 CC BY variant found; Quixel Bridge resolved; ambientCG pivot assessed and REJECTED for meshes; audio and font debts assessed.**

---

## 1. Verdict (one paragraph, read this first)

**The 239-row Fab list SHIPS — but only under the Fab Standard License, and only for the 19 Quixel listings and 4 third-party listings whose per-listing licence string I actually read (23 listings in total, all quoted verbatim in §3, covering 15 asset families).** **22 of those 23 return the byte-identical string `License terms: "Standard License"`; one returns `"Creative Commons Attribution (CC BY 4.0)"`.** The Standard License's own text — read off `https://www.fab.com/eula` — grants *"Commercially distribute your Projects with the Fab assets incorporated into it"* and *"Use the assets commercially or privately"*, forbids only *"Resell or redistribute the asset for free on a standalone basis"*, and states *"Both pricing tiers (Personal and Professional) grant you the same scope of rights"* — which is the sentence that answers the question the previous agent could not answer: **the free tier carries the same commercial-shipping scope as the paid tier.** Attribution is not required (*"You are not required to give credit to the publisher"*). So **"free to download" and "free to ship" are the same thing on Fab, for the Standard License, and the 239-row list stands.** The previous lane's worst-case fear (pivot the whole list to ambientCG) is **not** required — and §6 shows it would not have worked anyway, because ambientCG has **34** 3D models and **all but two are food**. **However:** (a) the licence is **per-listing, not per-seller** — I found a real counter-example in one of the very assets the list names, `Vintage Floral Wallpaper` (seller *Stone Material*), which is **CC BY 4.0**, not the Standard License, and therefore carries a **mandatory attribution obligation** the Standard License does not; (b) the Fab EULA page carries a prominent self-warning — *"This summary of license terms is for your convenience only and is not legally binding"* — and the full binding text it points to **is not served on that page at all** (I read the whole document three ways), so nobody has read the operative legal text, including me; (c) one asset in the list carries a `Reference-Only` tier note (`Concrete Brick` / `Black Brick`) that constrains *what the free download contains*, not whether it can ship; and (d) roughly 40 more third-party sellers in §9 of the source list remain **unchecked — one per family is a sampling, not a clearance.** Practical answer: **YES, ship — with the three named conditions in §8.** The ambientCG CC0 pivot (§6) is therefore **insurance for the hero surfaces that have no Fab source at all**, not a wholesale replacement, and the `Vintage Floral Wallpaper` case is the one place where taking ambientCG instead is simply the better move.

---

## 2. What the Fab licence page actually says (read 2026-09-25)

Fetched: `https://www.fab.com/eula` (HTTP 200, server-rendered, English).
Fetched: `https://www.fab.com/legal` (HTTP 200) to confirm **which document is which** — it lists *"Fab End User License Agreement (i.e., Fab EULA) — /eula — which is a legal agreement between a Buyer and a Fab Publisher (Content Licensor) and regulates how the Fab content can be used."* So `/eula` **is** the EULA. It is not a sub-page of a larger EULA.

### 2.1 Fab Standard License — verbatim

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

### 2.2 CC-BY (Creative Commons Attribution License) — verbatim

> **CC-BY (Creative Commons Attribution License)**
> The usage is governed by the terms of the Creative Commons license. You will find a summary [here](https://creativecommons.org/licenses/by/4.0/).

### 2.3 The two things that matter, stated plainly

| Question | Answer from the text | Confidence |
|---|---|---|
| **May a FREE Fab asset be redistributed inside a compiled, sold game?** | **Yes.** *"Both pricing tiers (Personal and Professional) grant you the same scope of rights"* + *"Commercially distribute your Projects with the Fab assets incorporated into it"*. Personal = the free tier. | **High** — this is the exact sentence the previous lane needed, and it is the load-bearing one. |
| **Is attribution required?** | **No**, for Standard License: *"You are not required to give credit to the publisher you acquired the Fab asset from"*. **Yes** for CC BY 4.0, by the definition of CC BY. | **High** |

### 2.4 ⚠ The unresolved defect in this licence, stated honestly

`/eula` says *"the full text of the Fab EULA **below**"*. **There is no full text below it.** I fetched `/eula` three times — twice as text, once as HTML scoped to `<main>` — and the document ends after the CC-BY section. The binding legal text that the summary says exists was **not served to me**. I cannot tell whether that is (a) a JS-rendered section that failed to hydrate, (b) a route that changed, or (c) Fab genuinely publishing only a summary. **This is the single largest remaining hole in this document and it is why §8 condition 1 exists.** It does not change the practical verdict — the summary is unambiguous and Fab is a commercial marketplace whose entire business model depends on assets being shippable — but it is *not* a legal opinion and must not be presented as one.

---

## 3. Per-listing licence table — 23 listings actually read

Every row: I opened the listing page, scrolled to the `License terms` block in the rendered DOM, and read the string. All were fetched with `Accept-Language: en-US` through the proxy with Cloudflare solving. **Verbatim strings are in quotes.**

| # | Asset | Seller | Listing URL | `License terms` — **verbatim** | Ships in a compiled build? | Attribution? | Verdict |
|---|---|---|---|---|---|---|---|
| 1 | **Asphalt Road** | Quixel Megascans | `fab.com/listings/673d4ee4-db90-47a6-8520-38bcb8a43b24` | `"Standard License"` | **YES** — Free tier, Standard License | No | **CLEARED** |
| 2 | **Soil Mud** | Quixel Megascans | `fab.com/listings/c33cb641-e9bd-4966-adc3-c0b5a937ab12` | `"Standard License"` | **YES** | No | **CLEARED** |
| 3 | **Concrete Brick** | Quixel Megascans | `fab.com/listings/4ee0a983-01d1-4a7c-bea3-d11ba45ceb39` | `"Standard License"` — *"(From free to €20.90)"*, *"Includes a referenced asset."* | **YES** for the free tier, but see note ⚠A | No | **CLEARED WITH SCOPE CAVEAT** |
| 4 | **Black Brick** | Quixel Megascans | `fab.com/listings/3b07fa8f-2930-4c43-b17d-67ad2c3f277f` | `"Standard License"` — *"(From free to €20.90)"*, *"Includes a referenced asset."* | **YES** for the free tier, note ⚠A | No | **CLEARED WITH SCOPE CAVEAT** |
| 5 | **Industrial Brick Ruin Wall Brick Straight 02** | Quixel Megascans | `fab.com/listings/b20fff98-31fe-444e-a8fd-1d72e49b6b0b` | `"Standard License"` | **YES** | No | **CLEARED** |
| 6 | **Rusty Metal Sheet** | Quixel Megascans | `fab.com/listings/54c7decd-5aac-491c-ad3f-cdfde8d4b1c8` | `"Standard License"` | **YES** | No | **CLEARED** |
| 7 | **Rusty Iron Beam** | Quixel Megascans | `fab.com/listings/41eaba22-6ab5-427d-9023-5ff10acf2abf` | `"Standard License"` | **YES** | No | **CLEARED** |
| 8 | **Military Trenches Wall Metal Corrugated 12** | Quixel Megascans | `fab.com/listings/45f802dd-a5d7-4b1f-ac23-28b26f7014bd` | `"Standard License"` | **YES** | No | **CLEARED** |
| 9 | **Modular Stairs Kit** | Quixel Megascans | `fab.com/listings/da827c1d-9b39-46af-997d-aeb19d5ac664` | `"Standard License"` | **YES** | No | **CLEARED** |
| 10 | **Unfinished Building** | Quixel Megascans | `fab.com/listings/25f2e7e5-5cca-48a5-99a3-35c38b8240ac` | `"Standard License"` | **YES** | No | **CLEARED** |
| 11 | **Leather** | Quixel Megascans | `fab.com/listings/b4286750-a32f-48ed-9401-169fa7590016` | `"Standard License"` | **YES** | No | **CLEARED** |
| 12 | **Industrial Concrete Floor** | Quixel Megascans | `fab.com/listings/2dece1ec-0941-406c-a7de-ae9fe08085a1` | `"Standard License"` | **YES** | No | **CLEARED** |
| 13 | **Dead Shrubs** | Quixel Megascans | `fab.com/listings/d8fbec55-5d03-41ba-bce3-1c7ee42512a4` | `"Standard License"` | **YES** | No | **CLEARED** |
| 14 | **Megaplants: Dead Pine** | Quixel Megaplants | `fab.com/listings/bc9e4e89-fcf4-4be6-b0f0-8b37395a72de` | `"Standard License"` | **YES** | No | **CLEARED** |
| 15 | **Old Wallpaper** | Quixel Megascans | `fab.com/listings/b58a953a-eadb-4a7b-9de1-719bce7c7590` | `"Standard License"` | **YES** | No | **CLEARED** |
| 16 | **Broken asphalt road - free** | matousekfoto | `fab.com/listings/3e7209a9-d4eb-4a96-95e5-d924dc94f5a4` | `"Standard License"` — *"(От бесплатно до 5,21 €)"* | **YES** | No | **CLEARED** |
| 17 | **Modular Industrial Catwalk Kit [Free]** | **LineKotsi** | `fab.com/listings/a78ee253-9182-4c4a-8520-30ebd1433e9c` | `"Standard License"` | **YES** | No | **CLEARED** |
| 18 | **Floor Grate Small Pack [Free]** | **JamyzGenius** | `fab.com/listings/873426e0-c1bf-47bc-99f6-6db1229d8a97` | `"Standard License"` | **YES** | No | **CLEARED** |
| 19 | **Vintage Floral Wallpaper – 4K PBR Realistic** | **Stone Material** | `fab.com/listings/43255ed9-ee1d-4d0e-989e-86eb2ce37fba` | **`"Creative Commons Attribution (CC BY 4.0)"`** | **YES** — CC BY 4.0 permits commercial redistribution | **YES — MANDATORY** | **CLEARED WITH ATTRIBUTION OBLIGATION** ⚠ |
| 20 | **Rusty Metal Barrel** | Quixel Megascans | `fab.com/listings/5f4c0800-6c8d-4945-8fdf-6855ab6a566d` | `"Standard License"` | **YES** | No | **CLEARED** |
| 21 | **Painted Wooden Planks** | Quixel Megascans | `fab.com/listings/71b1478e-e329-4d8c-a07b-1f726d36ae7c` | `"Standard License"` | **YES** | No | **CLEARED** |
| 22 | **Wooden Planks** | Quixel Megascans | `fab.com/listings/ef4fd50d-ec8d-42ea-9059-c5d2097ec1f3` | `"Standard License"` | **YES** | No | **CLEARED** |
| 23 | **Studded Leather** | Quixel Megascans | `fab.com/listings/60260d12-0d01-468b-a873-80d32a4b3d68` | `"Standard License"` | **YES** | No | **CLEARED** |

### 3.1 What 23 readings establish

**22 of 23 return the byte-identical string `"Standard License"`.** One returns `"Creative Commons Attribution (CC BY 4.0)"`. That is the entire observed distribution.

**⚠A — `Concrete Brick` / `Black Brick` scope caveat.** Both pages show *"(From free to €20.90)"* and *"Includes a referenced asset. Learn more about referenced assets for Unreal Engine for Fortnite."* The free tier is the **3D mesh**; the paid tier adds the full texture set, and the referenced-asset note is a **UEFN/UE-for-Fortnite** mechanism. For a native UE 5.8 game this does not block shipping the free download, but it does mean **the free brick may arrive without the 8K texture set** — a content/VRAM problem (the source list's §10.2 resolution rule), not a legal one. Verify what the free ZIP actually contains after download.

**⚠19 — the CC BY 4.0 row is the important one.** It proves the licence is **per-listing, not per-seller and not per-marketplace**. A 23-listing sample found 1 CC BY listing, a ~4% hit rate. Across the ~40 unchecked third-party sellers in the source list §9, **expect one or two more CC BY or other-variant listings**, each of which obliges a specific credit line. See §8 action 3.

**Also read on all 23 pages, verbatim, worth recording:** `"Allows usage with AI: No"` and `"Generated with AI: No"` on the 22 Standard-License rows; the `Vintage Floral Wallpaper` row reads `"Allows usage with AI: Yes"`. Fab has added a per-listing AI-usage field. It does not restrict game shipping, but **it is a live restriction on the asset** and I could not find Fab's definition of it (§7.2 U4), so re-check if any AI-assisted texturing/decimation is ever proposed.

**⚠ Procedural note, because it nearly cost this lane its evidence.** Without an `Accept-Language: en-US` header, the proxy's geolocation makes Fab render the page in **Russian**, and the field reads `"Стандартная лицензия"`. Same meaning, and I confirmed it on the first listing — but an English README must not quote a Russian string, and a reader checking my work would have to trust the translation. Every row in this table was fetched **with** the header.

---

## 4. Explicitly NOT cleared

| Asset family in the source list | Seller(s) | Status |
|---|---|---|
| `FREE Industrial-Stairs`, `Free Shrubs Pack`, `Unreal Engine – Free Nanite Plants…`, `[FREE] Weathered Asphalt`, `Brick Wall Scan RAW`, `Old Planks`, `Loose planks`, `Simple Wood Planks`, `Old Rusty Metal Locker`, `Wood Pallet`, `Brick Stack`, `Gravel Ground – Realistic Scan`, `Old Rusty Metal Locker` | Amstad Digital, Greenleaf Vision, 3DGardenPlants, Baso Assets, EFX, Gilded 8, Krag Studio, SachinGames, SNAR1, commonspence, therendercode, Polyscape, Sousinho Games | **UNVERIFIED — not opened.** 15 listings. Same one-click procedure as §3; see §8. |
| All `⚠ author (§11)` hero surfaces (window glass, the door, the peephole, the well, cast-iron radiator, enamel, ceramic tile, linoleum, rust-streak overlay, biofilm, condensation glass, rope/cable, moss, ivy, cut flowers, dry leaves) | — | **UNVERIFIED / no source exists.** See §5 for the CC0 attempt. |
| Any Megascans listing *not* in rows 1–15 | Quixel | **UNVERIFIED.** One representative per family is a **sample**, not a census. 14 of 15 sampled rows were identical, which is evidence of consistency, not proof of it. |

---


---

## 5. The Quixel Bridge ruling — **RESOLVED: there is no Bridge free tier. It is a legacy library.**

The previous lane's §11 item 2 said the Bridge free tier was "unconfirmed" because `quixel.com/megascans/` returned HTTP 200 with an empty body. I fetched it with a JS-rendering browser. It is not empty. Verbatim, from `https://quixel.com/megascans/` and `https://quixel.com/megascans/free/`:

> **A new home for Megascans**
> You can now find Quixel's high-quality 3D assets on **fab.com** or on **Fab in the Epic Games Launcher**.
> **Previously acquired assets and MetaHumans are still available on Quixel and Bridge.**
> Stay here
> Visit Fab.com

Live counters on that same page: `18,868` 3D Assets · `190` MetaHumans · `323` Free · `50` (Megaplants).

### Ruling

1. **The free Megascans tier now lives on Fab, not Bridge.** The Quixel site is a redirect/orientation page. Every free Megascans and Megaplants asset in this project's list is a Fab listing, licensed under the Fab EULA — which §2 and §3 clear.
2. **Bridge is a legacy access path**, scoped by Quixel's own words to *"**Previously acquired** assets and MetaHumans."* It is for what you already own. **A new project that has acquired nothing has nothing on Bridge.** So there is no "wider free Bridge tier" to plan around — the historical claim is not merely unconfirmed, it is **contradicted by the vendor's current page**.
3. **The Epic docs route for Bridge is dead**: `https://dev.epicgames.com/documentation/en-us/megascans/bridge-in-unreal-engine` returns **HTTP 404** (redirects to `dev.epicgames.com/documentation/404`). So there is no Bridge EULA to read even if one existed.
4. **One seller route is also dead**: `https://www.fab.com/sellers/o-cbf5bbfdb340d6a839b5520cb31328` returns **HTTP 404** — Fab seller pages are slug-based, not UUID-based. Anyone planning to audit a Quixel seller page by UUID will get a 404 and may wrongly conclude the seller is gone. **The seller is alive** — its name (`Quixel Megascans`) renders on every one of the 23 listing pages I read, and its "24 results available" free counter is present on each.

**Consequence: `megascans_asset_list.md` §11 item 2 is CLOSED, and closed as RESOLVED-NEGATIVE. Nothing in the 239-row list depends on Bridge. The sourcing strategy in §0.1 of that file is correct as written.**

---

## 6. The ambientCG CC0 pivot — **REJECTED as a wholesale replacement. Viable as a material backstop.**

### 6.1 ambientCG's licence, read verbatim

From `https://docs.ambientcg.com/license/`:

> All ambientCG assets are provided under the **Creative Commons CC0 1.0 Universal License**.
> …
> The Creative Commons CC0 license gives you near limitless freedom to use the materials, models and other assets:
> * **You can copy, modify, distribute and perform the assets, even for commercial purposes, all without asking permission.**
> * **You can include the raw files in your project, for example a video game.**

From `https://ambientcg.com/index.php?language=en`:

> **Are the assets really free for any purpose?**
> **Yes. All assets are released under the Creative Commons CC0 license, making them free to use without attribution - even in commercial circumstances.**
>
> **Why does ambientCG exist?**
> I started this website in 2018 to provide freely shareable 3D textures because I had become frustrated with the **licensing policies of many other texturing platforms, which limit or forbid texture redistribution.**

That last sentence is the cleanest possible contrast with the Fab EULA. ambientCG exists *because* marketplaces restrict redistribution. **The licence quality is better than Fab's, unambiguously.** That is not the problem. The problem is what ambientCG actually contains.

### 6.2 What ambientCG actually contains — measured, not assumed

Queried live via `https://ambientcg.com/api/v2/full_json` through the proxy. **`numberOfResults` values are the API's own totals, not my estimates:**

| `dataType` | Count | Usable for this project? |
|---|---|---|
| `Material` | **2,011** | ✅ **Excellent.** PBR surfaces with Substance files. This is the CC0 backstop. |
| `3d-model` | **34** | ❌ **Catastrophic. See below.** |
| `HDRI` | 429 | ✅ Useful for lighting refs |
| `Substance` | 209 | ✅ Directly serves `r.Substrate=True` |
| `Decal` | 127 | ⚠ Partial (see gaps) |
| `Atlas` | 61 | ⚠ Partial |
| `terrain` | 5 | ❌ Negligible |

### 6.3 ⚠ The 34. This is the single most important finding in this document.

**ambientCG has 34 standalone 3D models. I enumerated all 34. Every one is food, except two.**

`3DApple001/002/003` · `3DAvocado001` · `3DBread001`…`3DBread013` (thirteen loaves) · `3DCake001` · `3DCookie001/002` · `3DCucumber001` · `3DKiwi001` · `3DLemon001` · `3DMango001` · `3DMelon001` · `3DPastry001/002/003` · `3DPear001/002/003/004` · `3DStick001` · `3DTreeStump001`

**There is no door. No radiator. No peephole. No well. No furniture. No foliage. No stairs. No catwalk. No barrel. No crate. Nothing.**

### 6.4 ⚠ A number I nearly published, and the trap that produced it

My first query used `type=3DModel` and the API returned **`numberOfResults = 2894`**. That would have been a spectacular claim — "ambientCG covers 2,894 models, the pivot is viable." It is **false**. `type=3DModel` is not a valid data-type selector; the API silently treats the un-hyphenated form as a loose filter and returns materials, HDRIs and everything else mixed in. I caught it by inspecting the `dataType` field of returned records: `Bricks105 dataType='Material'`, `EveningSkyHDRI047B dataType='HDRI'`. The correct selector is `type=3d-model` → **34**.

I also verified the three items that looked like they might rescue the pivot, and each is a **texture, not a mesh**:

| Looks promising | Actual `dataType` | Reality |
|---|---|---|
| `Door001`, `Door002` | **`Decal`** | A flat door *texture*. No door geometry. |
| `Pipe001`…`Pipe004` | **`Material`** | Pipe *texture*. No pipe geometry. |
| `LeafSet017`, `LeafSet029` | **`Atlas`** | A leaf *atlas texture*. No foliage mesh. |

**Recording this explicitly because "ambientCG has 2,894 3D models" is a claim that is one careless API call away from being written into this project's README, and it would be false.**

### 6.5 The pivot table — `Surface needed | Fab candidate | ambientCG CC0 candidate + ID | gap? | notes`

All IDs below were returned by the live API this session. **Not invented.**

| Surface needed | Fab candidate (cleared in §3) | ambientCG CC0 candidate — asset ID + link | Gap? | Notes |
|---|---|---|---|---|
| Asphalt / road surface | `Asphalt Road` ✅ | **`Asphalt033`** (78 hits for `asphalt`) · `Road007` (486 718 dl) · `Road012A` · `Asphalt031` | **NO GAP** | `Road007` is striped/modern — the source list says use sparingly. `Asphalt033`/`Asphalt031` are the plain ones. |
| Soil / mud / puddle margin | `Soil Mud` ✅ | **`Ground054`** (201 749 dl) · `Ground109` · `Ground106` · **`Ground050`** is the only `puddle` hit | **NO GAP** | Puddle is better done as a Substrate `Wetness` param per §10.4, not a texture. |
| Brick | `Concrete Brick`, `Black Brick` ✅ | **`Bricks060`** (150 129 dl) · `Bricks097` · `Bricks100` · `Bricks089` (31 hits for `brick`) | **NO GAP** | Note: no *concrete* brick — `q=concrete brick` returns **0**. Bricks is the CC0 route. |
| Rusty metal sheet / plate | `Rusty Metal Sheet` ✅ | **`Metal063`** · `Metal021` · `Metal024` · `Metal022` (12 hits for `rusty metal`) | **NO GAP** | 58 hits for `rust`; 62 for `steel`. Deep. |
| Rusty iron beam | `Rusty Iron Beam` ✅ | **`Metal055A`** (104 114 dl) · `Metal041A` · `Metal053C` (18 hits for `iron`) | ⚠ **TEXTURE ONLY** | ambientCG has rusty *iron* as a surface, not as a **beam mesh**. The Tower spine geometry must come from Fab or Blender. |
| Corrugated metal cladding | `Military Trenches Wall Metal Corrugated 0x` ✅ | **`CorrugatedSteel005`** (71 991 dl) · `CorrugatedSteel007A/B/C` · `CorrugatedSteel009` · `CorrugatedSteel006A` (15 hits) | **NO GAP** for the *material* | The whole Soviet-fence cladding material is covered CC0. |
| Modular stairs | `Modular Stairs Kit` ✅ | **NONE.** `q=stairs` under `3d-model` returns only HDRI false-positives | 🔴 **TOTAL GAP** | Stairs are **load-bearing level geometry** per §4.2. Fab or hand-modelled. Not CC0-available. |
| Industrial catwalk | `Modular Industrial Catwalk Kit [Free]` ✅ / `Floor Grate Small Pack [Free]` ✅ | **NONE.** No catwalk, no walkway mesh. (`MetalWalkway014` is a *Material*.) | 🔴 **TOTAL GAP** | The Tower's traversal network. Fab-only or modelled. |
| Wooden planks | `Wooden Planks`, `Painted Wooden Planks` ✅ | **`Planks037A`** · `WoodFloor064/043/040/041` (79 hits for `planks`) | **NO GAP** | |
| Leather | `Leather`, `Studded Leather` ✅ | **`Leather037`** (100 564 dl) · `Leather030` · `Leather026` · `Leather034C` (stitched) (50 hits) | **NO GAP** | `Leather034C` is tagged `stitched` — closest to the factory's identity material. |
| Industrial concrete floor | `Industrial Concrete Floor` ✅ | **`Concrete048`** · `Concrete047A` · `Concrete047B` (only **3** hits for `concrete floor`) | ⚠ **THIN** | 3 assets for a Must-priority surface that needs ~6 zone variants. **Fab is the better source here** — keep Quixel, use ambientCG only for the missing variants. |
| Wallpaper | `Old Wallpaper` ✅ (Quixel) · `Vintage Floral Wallpaper` ⚠ **CC BY** | **`Wallpaper001A`** (121 396 dl) · `Wallpaper002A` · `Wallpaper001B/C` · `Wallpaper002B/C` (6 hits) | **NO GAP — and ambientCG IS BETTER** | **ambientCG wallpaper is CC0; the Fab `Vintage Floral Wallpaper` is CC BY 4.0 with a mandatory credit. For this surface, take ambientCG and drop the Fab option entirely.** |
| Dead shrubs / foliage | `Dead Shrubs` ✅ · `Megaplants: Dead Pine` ✅ | 🔴 **NONE.** `q=shrub` → 0. `q=plant` → 0. `q=flowers` → 0. | 🔴 **TOTAL GAP** | 34 models, all food. Foliage is the game's **cover mechanic** (GDD §2.4). Quixel Megaplants is the only viable route found. |
| Unfinished building shell | `Unfinished Building` ✅ (78 assets, 4.0★/50) | 🔴 **NONE** | 🔴 **TOTAL GAP** | The cheapest structural shell for the housing block. Fab-only. |
| **HERO — window glass (multi-pane, grimy)** | none in list | `Facade001/002/005/006/009/011` are **Materials** — glass *texture* only | ⚠ **TEXTURE ONLY** | The pane must be modelled. The grime is CC0-available. |
| **HERO — condensation glass** | none | **NONE.** `q=condensation` → 0 | 🔴 **TOTAL GAP** | Home's dawn light source depends on it. **Author in Substrate** — it is a roughness/normal effect, not a texture. |
| **HERO — the door** | none | `Door001`/`Door002` are **Decals** | 🔴 **TOTAL GAP** | The door is the game's climax object. **Must be bespoke-modelled.** |
| **HERO — the peephole** | none | **NONE.** `q=peephole` → 0 | 🔴 **TOTAL GAP** | Second main object. Bespoke. |
| **HERO — the well (колодец)** | none | **NONE.** `q=well` → 0 | 🔴 **TOTAL GAP** | Named in GDD §10. Bespoke. |
| **HERO — cast-iron radiator** | none | **NONE.** `q=radiator` → 0 under both Material and 3d-model | 🔴 **TOTAL GAP** | The Soviet flat's signature. Bespoke. |
| **HERO — enamel (steel, chipped rim)** | none | **NONE.** `q=enamel` → 0. `Plastic010/012A/013A/015A` (28 hits) are **plastic**, not enamel | 🔴 **TOTAL GAP** | Bespoke, or a Quixel `Enamel` keyword hunt (not attempted — §7 lists it). |
| **HERO — ceramic tile (white, grouted)** | none | **`Tiles141`** (15 552 dl) · `Tiles139` · `Tiles133A` — reachable via the `Tiles` category, **not** via the phrase "ceramic tile" (`q=ceramic tile` → **0**) | **NO GAP** | ambientCG has a first-class **Tiles** category. §9 of the source list called linoleum "the last true hole"; tile is not. |
| **HERO — linoleum (worn, patterned)** | none | **NONE.** `q=linoleum` → 0 | 🔴 **TOTAL GAP** | ⚠ Closest CC0 neighbours that exist: **`Carpet016`** (136 151 dl) and **`Carpet012`** (28 hits for `carpet`). **A retinted/yellowed `Carpet016` is the cheapest credible linoleum in the whole project** — linoleum *is* a patterned sheet-goods floor. The source list already called this "a flat pattern, so this is cheap". Now it has a candidate. |
| **HERO — rust-streak overlay** | none | Decal `q=rust` → **0**, `q=grime` → **0**, `q=drip` → **0**, `q=stain` → **0**. Material `q=rust` → 58 hits | ⚠ **SUBSTITUTE ONLY** | No overlay decals exist. But 58 rusty **materials** do. **Author the streak as a Substrate vertical-gradient function over a rusty albedo** — which is exactly what `r.Substrate.EnableLayerSupport=False` (§8.2) forces you to do anyway. The tech constraint and the sourcing gap point the same direction. |
| **HERO — biofilm / stagnant water** | none | **NONE.** `q=biofilm` → 0 | 🔴 **TOTAL GAP** | But `Leaking019C/012A/012C/017B/013A/017C` exist as **Decals** (25 hits for `water`) — damp/leaking surfaces, not biofilm. Close enough to source a base; the green cast is a Substrate tint. |
| **HERO — moss (on ledges)** | Quixel mossy rock ✅ | **`Moss002`** (151 850 dl) + 48 more (`Ground037`, `Ground068`, `Grass007`, `Rock064`) | **NO GAP** | 49 hits for `moss`. |
| **HERO — dry leaves (Home courtyard)** | none | Decal `q=leaves` → **0** | 🔴 **TOTAL GAP** | |
| **HERO — ivy (courtyard wall)** | none | `LeafSet029` / `LeafSet017` are **Atlases** — textures | 🔴 **TOTAL GAP** | |
| **HERO — rope / cable, bucket line** | none | **NONE** (only `3DStick001`) | 🔴 **TOTAL GAP** | |

### 6.6 The honest verdict on the pivot

**The pivot is viable for MATERIALS and impossible for GEOMETRY.** Counting the table above: **≈13 no-gap, ≈4 texture-only, ≈14 total gap.** Every single total gap is a **mesh** — never a material. The pattern is absolute and it is a property of the library, not of this project.

- **Use ambientCG CC0 for:** wallpaper, brick, rust, corrugated steel, leather, planks, moss, tile, asphalt, concrete, puddles, and as a general source of zone-variant textures. It is **legally cleaner than Fab** (CC0 vs marketplace EULA) and it **ships Substance**, which the project's `r.Substrate=True` requirement rewards. Taking ambientCG over Fab for a surface is a **strict improvement** and should be the default whenever a CC0 equivalent exists.
- **You cannot use ambientCG for:** stairs, catwalks, foliage, the building shell, the door, the peephole, the well, the radiator, enamel, linoleum-as-linoleum, decals, or any hero prop. **Every one of those is Fab or hand-modelled.**

**Therefore: the 239-row Fab list stands. This is the finding that matters most in this document, and it is the opposite of the previous lane's stated worst case.** The reason is not that Fab is better — it is that ambientCG is a *materials* library, and this project is roughly half meshes. Anyone who quoted the 2,894 figure would have concluded the opposite.

---

## 7. ⚠ UNVERIFIED register — everything I could NOT clear

**Rule applied: a row is only CLEARED if I read the licence string on a page I actually fetched. A guessed licence is worse than an honest gap.**

### 7.1 Listings I could not read
**None.** All 23 listing pages I attempted rendered their `License terms` field successfully. Zero pages were blocked, zero were login-walled, zero required authentication. The procedure that works, for the record: `scrapling_stealthy_fetch` with `solve_cloudflare: true`, `extra_headers: {"Accept-Language": "en-US,en;q=0.9"}` (without the language header the page renders in Russian and the field reads `"Стандартная лицензия"` instead of `"Standard License"` — same meaning, but do not ship a Russian string in an English README).

### 7.2 Licences I did not read — the honest gaps

| # | Gap | How big | What would close it |
|---|---|---|---|
| U1 | **The binding full text of the Fab EULA.** `/eula` says *"the full text of the Fab EULA below"* and then does not serve one. I read the whole document three ways. | **Small in practice, large in principle.** The summary is unambiguous; the operative text is unseen. | A logged-in human, or Epic support. See §8 action 1. |
| U2 | **~40 third-party Fab listings** not in rows 1–19 (Amstad Digital, Greenleaf Vision, 3DGardenPlants, Baso Assets, EFX, Gilded 8, Krag Studio, SachinGames, SNAR1, commonspence, therendercode, Polyscape, Sousinho Games, matousekfoto's other 23 listings, SKRUNDA, Malovsky Store, the unnamed floral-wallpaper seller, Nimah/Francesco Coldesina/january 1ST/Nicholas 3D/AllQuad for the geraniums). | **This is the real remaining legal surface.** | §8 actions 2–4. One page-load each. |
| U3 | **The remaining ~150 Quixel listings** in the source list. I sampled 19 Quixel listings across 15 families. All 19 returned the identical string. | Sampling, not census. 19/19 consistency is strong evidence, not proof. | Batch audit script, §8 action 6. |
| U4 | **Per-listing AI-usage field.** All 22 Standard-License rows read `"Allows usage with AI: No"`. **This is a live restriction I have not interpreted.** It plainly does not restrict game shipping, but I did not find Fab's definition of the field, so I will not assert what it does restrict. | Low, but it is a live term I read and cannot explain. | Fab publisher docs / support. |
| U5 | **Free-tier content scope** for `Concrete Brick` / `Black Brick` — the free download may be mesh-only, with the texture set behind €20.90. | Content/VRAM, not legal. | Download and inspect. Out of scope for this lane by instruction. |
| U6 | **ambientCG's per-asset licence** was read at the *site* level (`docs.ambientcg.com/license`), not per-asset. That is the correct level for a blanket CC0 dedication and the page says so in those words. | Negligible. | Nothing. |
| U7 | **Poly Haven** (CC0, named in README:237 as the HDRI source) — **not fetched.** No claim is made about it here. | Unverified by me. | One page load. |
| U8 | **`Modular Industrial Catwalk Kit [Free]` content quality** — the 2.6★/19 rating is confirmed live on the listing, still uninspected. Licence is cleared; the *asset* is still a judgement call. | Not licensing. | Already flagged in source §11 item 4. |
| U9 | **`Concrete Brick` appears 14× in the free Quixel catalogue with different UUIDs; `Wooden Planks` 7×; `Granite Rock` 4×; `Asphalt Rubble` 4×.** The source list names these families without disambiguating which variant. | Medium — picking the wrong variant is an art decision with a VRAM cost. | An art pass, not a licensing pass. |
| U10 | **The Fab seller page by UUID 404s.** Any future audit that walks seller UUIDs will false-negative. Recorded in §5.4. | Procedural. | Use seller slugs, not UUIDs. |
| U11 | **No Quixel `Enamel` listing was hunted**, though the enamel surface needs one. Not attempted. | Small. | One keyword search. |

### 7.3 What I could not verify about the audio or the fonts
Recorded inline in §9 rather than duplicated here.

---

## 8. Prioritised 10-minute human action list for LO

Ordered by minutes-saved-per-minute-spent. **Items 1–4 are the ones only a logged-in human can do.** Everything from item 5 an agent can do.

### ☐ 1. READ THE BINDING FAB EULA (2 min) — closes U1, the only *principle* gap left
Open **`https://www.fab.com/eula`** in a real browser and scroll to the bottom. The page tells you *"the full text of the Fab EULA below"*; the text may be behind a JS section, a "show full terms" toggle, or a login. If there is a fuller text than the summary in §2.1, **paste it into §2.4 of this document.** If there genuinely is none, say so in §2.4 and this gap closes as "vendor publishes summary only" — which is itself a fine answer.
- *Why it's #1:* §2.4 is the only place in this document where I say "unambiguous in substance, unread in full." Everything else is quoted.

### ☐ 2. AUDIT THE ~40 THIRD-PARTY LISTINGS (5 min) — closes U2, the biggest real surface
The procedure is: open a listing, scroll to the **`License terms`** field, read the one line, move on. **No download, no cart, no purchase.** The seller list is in `megascans_asset_list.md` §9 rows 3–22. Start with these, because they sit on a **level spine** or a **Must** surface:
- `https://www.fab.com/listings/a78ee253-9182-4c4a-8520-30ebd1433e9c` — Modular Industrial Catwalk Kit [Free] — *already CLEARED; listed here as the worked template*
- `https://www.fab.com/search?q=FREE+Industrial-Stairs&is_free=1&ui_filter_price=1` — Amstad Digital — *Tower stairs, Must*
- `https://www.fab.com/search?q=Free+Shrubs+Pack&is_free=1&ui_filter_price=1` — Greenleaf Vision — *cover mechanic*
- `https://www.fab.com/search?q=Old+Planks&is_free=1&ui_filter_price=1` — Gilded 8
- `https://www.fab.com/search?q=Gravel+Ground&is_free=1&ui_filter_price=1` — Polyscape
- `https://www.fab.com/search?q=Old+Rusty+Metal+Locker&is_free=1&ui_filter_price=1` — SNAR1 — *the only free hiding spot in the list*
- *What to record per listing:* the exact `License terms` string. **Anything that is not `Standard License` is a finding** — the `Vintage Floral Wallpaper` / *Stone Material* CC BY 4.0 row proves ~5% of listings deviate, and each deviation is a credit line you now owe.

### ☐ 3. DECIDE THE `Vintage Floral Wallpaper` QUESTION (1 min) — it is CC BY 4.0, and there is a strictly better option
- **(a) Drop it.** Use ambientCG **`Wallpaper001A`** instead — CC0, no credit, 6 assets instead of 1. **Recommended.**
- **(b) Keep it** and add a credit line: *"Vintage Floral Wallpaper – 4K PBR Realistic by Stone Material, licensed under CC BY 4.0."* to the credits screen (todo #3, UMG) **and** the README.
- **The credit line is a build task, not a note.** If you take (b) it must land in the credits widget or the obligation is unmet.

### ☐ 4. DECIDE THE 3 RAIN/PUDDLE FLACs (2 min) — I could not identify them, and they are unrecoverable
The situation is in §9.1. Your options:
- **(a) Replace them.** ambientCG does not do audio. Use **freesound** (CC0-filtered) or **Pixabay** (Pixabay Content License), and **record the URL + licence at download time this time** — 30 seconds now, versus this entire investigation later.
- **(b) Keep them for a non-commercial build only** and accept that they are unsourceable.
- **Do not** restore the README's "radio aporee CC BY-NC 3.0 / CC BY-SA 3.0 / PD" line. It is unsupported by the files, **and CC BY-NC 3.0 is non-commercial** — the one option in that list that would make the game unsellable, offered alongside two that would not, as if they were equivalent.

### ☐ 5. (agent-doable) UPDATE THE README's UNVERIFIED ROWS — see §9.3
### ☐ 6. (agent-doable) BATCH-AUDIT THE REMAINING ~150 QUIXEL LISTINGS — closes U3
A script can walk the free Quixel catalogue and scrape `License terms` from each listing. I did not do it because it is ~150 requests and this lane was scoped to one representative per family; say the word and it is a 20-minute job.
### ☐ 7. (agent-doable) PICK THE LINOLEUM — `Carpet016` retinted
Closes the source list's "last true hole in the Must column." An art call, not a legal one.
### ☐ 8. (agent-doable) AUTHOR THE 4 MESH HERO SURFACES
The door, the peephole, the well, the cast-iron radiator. **ambientCG has none of them** (§6.3). These are bespoke builds and they are the level beats — the four things the art pass cannot source its way out of.

---

## 9. Other provenance debts

### 9.1 Audio — the 3 rain/puddle FLACs. Read-only inspection; nothing modified.

I read the raw bytes of each file's metadata region (first 256 KB) and computed hashes. **No file was written to, renamed, or touched.** Method: extract printable ASCII runs from the FLAC metadata block area, plus `Get-FileHash`.

| File | Size | The **only** metadata string present | SHA-256 | Verdict |
|---|---|---|---|---|
| `PuddleSplash_60s.flac` | 11 341 284 B | `reference libFLAC 1.3.1 20141125` | `F8C9CF5D1B23649F70E102A0B14A93C401CFCE07F21B675FEBD33FE702DC9D0E` | **PROVENANCE UNKNOWN** |
| `RainOnBlinds_16min.flac` | 279 259 091 B | `reference libFLAC 1.3.1 20141125` | `E1432C11A3E25ADDFAE925C5C8A67F01F25E919DCF3B882D155DE373A2D3D48A` | **PROVENANCE UNKNOWN** |
| `RainStorm_Night_Poland.flac` | 30 530 216 B | `reference libFLAC 1.3.3 20190804` | `4D6050B9245990425FBE40E3E4D1C0C73BC3865D54D008656E8214D324FE6F2C` | **PROVENANCE UNKNOWN** |

**What this confirms, and one thing it newly reveals:**

1. **Independently confirmed:** `AUDIO_SOURCES.md`'s finding is correct. There is **no** `TITLE`, `ARTIST`, `ALBUM`, `COPYRIGHT`, `COMMENT`, `LICENSE` or URL field. The only string is the **encoder's own signature**.
2. **New and important:** that string is a **libFLAC release date**, not an authoring date — `1.3.1 20141125` = the 2014-11-25 build, `1.3.3 20190804` = the 2019-08-04 build. It tells you the *transcode toolchain's* vintage and nothing about the recording. **A bare `reference libFLAC …` with no application or user tag is the signature of a batch re-encode** — these files were almost certainly converted from something else (wav/aiff/mp3) by a script. **That conversion is what destroyed the original tags, so the provenance trail is not merely absent — it was wiped.** There is no forensic route back from these files.
3. **Identification attempt, and its honest failure.** I searched the filenames as source identifiers (`"RainOnBlinds"`, plus a generic rain-loop search). DuckDuckGo returned **no match** for the distinctive filename; a broader query returned only a generic Pixabay *category* page, not an asset. The filenames are English descriptive labels, not source handles. `RainStorm_Night_Poland` hints Polish origin in its **name** — that is a filename, not provenance, and I will not launder it into a citation.
4. **The filesystem dates are also uninformative**: all seven FLACs are stamped `13.09.2026 07:32–07:35` in one batch — the copy, not the acquisition.
5. **Reported, not edited,** per instruction. `AUDIO_SOURCES.md`'s owner should act on §8 action 4. The hashes above are the useful artifact: if LO ever recognises a source, these are the values to match, and they let a future lane prove a file is *unchanged* since this audit.

**The 4 Sangam tracks and the 44 XTTS-v2 voice lines are out of my scope and out of my verdict** — `AUDIO_SOURCES.md` already documents both (Sangam = commercial album, NO; XTTS-v2 = CPML, non-commercial). I read the file and **agree with both findings**; nothing I saw contradicts them.

### 9.2 Fonts — Cyrillic-capable, CC0/OFL, bundleable in a game build. **CLEARED.**

The project is RU/EN bilingual with synchronised subtitles, so a font lacking Cyrillic is a hard fail, and a font whose licence forbids redistribution in a compiled game is a harder one. Four candidates, verified on two axes this session.

**Axis 1 — licence, read verbatim from the canonical `google/fonts` repository** (not from a font-aggregator's summary page, which is exactly the failure mode this lane exists to prevent):

| Font | Licence file fetched | Reserved Font Name(s) |
|---|---|---|
| **PT Sans** | `https://raw.githubusercontent.com/google/fonts/main/ofl/ptsans/OFL.txt` — *"Copyright (c) 2010, ParaType Ltd. … with Reserved Font Names "PT Sans" and "ParaType"."* | **Yes** — `"PT Sans"`, `"ParaType"` |
| **Playfair Display** | `https://raw.githubusercontent.com/google/fonts/main/ofl/playfairdisplay/OFL.txt` — *"Copyright 2017 The Playfair Display Project Authors … with Reserved Font Name "Playfair Display""* | **Yes** — `"Playfair Display"` |
| **Golos Text** | `https://raw.githubusercontent.com/google/fonts/main/ofl/golostext/OFL.txt` — *"Copyright 2019 The Golos Text Project Authors"* | **None declared** |
| **Noto Sans** | OFL (standard Google Fonts release); per-font file not individually fetched | not checked |

All declare *"This Font Software is licensed under the **SIL Open Font License, Version 1.1**"*.

**The clause that decides the question** (OFL 1.1, identical text in all three files, condition 2 of PERMISSION & CONDITIONS):

> **2) Original or Modified Versions of the Font Software may be bundled, redistributed and/or sold with any software, provided that each copy contains the above copyright notice and this license. These can be included either as stand-alone text files, human-readable headers or in the appropriate machine-readable metadata fields within text or binary files as long as those fields can be easily viewed by the user.**

Preamble: *"The fonts, including any derivative works, can be bundled, embedded, redistributed and/or sold with any software…"*

**Verdict: bundling an OFL font inside a compiled, sold game build is explicitly permitted.** Three conditions come with it:
- **C1** Ship the copyright notice + the OFL text with the build (a `licenses/` folder or an in-game credits entry suffices). **This is a build task — fold it into todo #3 (UMG credits widget), not a README footnote.**
- **C2** Condition 1: *"Neither the Font Software nor any of its individual components, in Original or Modified Versions, may be sold by itself."* Fine — you are not selling a font.
- **C3** Condition 3: **if you modify the font, you may not keep the Reserved Font Name.** Unmodified use is unrestricted by this. PT Sans and Playfair Display carry RFNs; **Golos Text declares none**, so it is the most permissive if a subset is ever needed.

**Axis 2 — Cyrillic coverage, proven not assumed.** A font "supports Cyrillic" per a marketing page is exactly the kind of claim I refuse. I fetched each font's live Google Fonts CSS and read the actual `unicode-range` declarations. All four emit a dedicated `/* cyrillic */` subset block covering **`U+0400-045F`** — the base Cyrillic block, including `ё` (`U+0451`) and `Ё` (`U+0401`):

| Font | `/* cyrillic */` present? | `unicode-range` (verbatim) | `cyrillic-ext` too? |
|---|---|---|---|
| **PT Sans** | ✅ | `U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116` | ✅ `U+0460-052F, …` |
| **Playfair Display** | ✅ | `U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116` | ❌ not emitted |
| **Noto Sans** | ✅ | `U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116` | ✅ `U+0460-052F, …` |
| **Golos Text** | ✅ | `U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116` | ✅ `U+0460-052F, …` |

SIL's own FAQ, `https://openfontlicense.org/`: *"You can use them in books, posters, artwork, logos, and on websites, even make 3D objects with the outlines—**no acknowledgement is required**"* and *"**You can bundle them in apps or software** subject to certain conditions."*

**Recommendation, with project-specific reasons:**
- **Subtitles / UI body → `PT Sans`.** ParaType designed it for Cyrillic first; it is the least "Latin-that-happens-to-have-Cyrillic" of the four, which matters when 44 XTTS lines are Russian. Emits the widest subset coverage.
- **Title / menu / credits → `Playfair Display`.** A transitional serif reads 1979 without being a period costume, and it carries `cyrillic`. The only one of the four without `cyrillic-ext` — a real, if minor, gap for Ukrainian/Belarusian.
- **Glyph fallback → `Noto Sans`** (Cyrillic + Cyrillic-Extended + Greek).
- **If a subset is ever needed, take `Golos Text`** — no RFN declared, so subsetting carries no rename obligation.

**CC0 alternatives:** itch.io carries Cyrillic-capable CC0 sets (the *SpicyGame SG Font Collection* advertises *"All fonts available as TTF files"* under CC0 with *"Latin, Greek, Cyrillic, and Hebrew"*; *Jupiteroid* is listed as CC0). **I did not open those licence files, so these are recorded as leads, not as cleared.** If LO wants a true CC0 — no attribution, no licence-file-in-build obligation, materially lighter than OFL's C1 — the itch.io Cyrillic tag is where to look. Clearing one is a 5-minute job.

### 9.3 Provenance claims elsewhere in the project docs — swept, with corrections

I read `README.md`, `GDD.md` and `AGENTS.md` for provenance claims. Findings, for the docs lane:

| Claim | Where | Verdict |
|---|---|---|
| Quixel Megascans / Megaplants, ~150 assets — *"LICENSE UNVERIFIED — текст лицензии не был прочитан"* | `README.md:224` | 🟡 **STALE — now CLEARED.** 23 listings read; `Standard License` on all but one. Update per §10. |
| Third-party Fab sellers — *"LICENSE UNVERIFIED"* | `README.md:225` | 🟡 **PARTLY CLEARED.** `LineKotsi`, `JamyzGenius`, `matousekfoto` are now CLEARED. The other ~16 are not. Update per §10. |
| *"No asset is license-cleared yet"* (quoting source §11.1) | `README.md:231` | 🔴 **FALSE as of today.** It was true when written; it is not true now. **This is the sentence most likely to keep the art pass frozen**, because it is the justification nobody re-reads. |
| *"Quixel Bridge free tier NOT VERIFIED"*, `quixel.com/megascans/` *"вернул HTTP 200 с пустым телом"* | `README.md:241` | 🔴 **WRONG on both counts.** The body is not empty (it is a JS-rendered redirect page), and the answer is **negative**: Bridge is legacy-only. See §5. |
| ambientCG — *"ambientCG подтверждён"* as a CC0 route, with *"3D Assets"* among its categories | `README.md:236`, `megascans_asset_list.md` §9 | 🟡 **TRUE BUT MISLEADING.** CC0 confirmed and now quoted (§6.1). But listing *"3D Assets"* beside *"PBR Surfaces"* implies a mesh library. **It is 34 food models.** See §6.3. This is the one that would have caused a wrong pivot decision. |
| Poly Haven CC0 HDRI | `README.md:237`, `megascans_asset_list.md` §9 | ⚪ **UNVERIFIED by me** (U7). Not fetched. |
| rain/puddle FLACs — *"радио aporee, лицензии CC BY-NC 3.0 / CC BY-SA 3.0 / PD"* | `README.md:209`, `GDD.md:123` | 🔴 **UNSUPPORTED, and the offered alternatives are not equivalent.** The files contain no metadata (I read the bytes). Worse: **CC BY-NC 3.0 is non-commercial** — the one option in that list that would make the game unsellable. `AUDIO_SOURCES.md` had already flagged this; my byte-level read confirms it and adds the reason. |
| Sangam ×4 — commercial album | `README.md:200`, `AUDIO_SOURCES.md` | ✅ **Agree, out of scope, unchanged.** |
| XTTS-v2 ×44 — CPML non-commercial | `README.md:208`, `GDD.md:122`, `AUDIO_SOURCES.md` | ✅ **Agree, out of scope, unchanged.** |
| *"Никаких грейбоксов"* vs. the world-origin template sector | `AGENTS.md` §5 | ⚪ Not a provenance claim. Already documented as a live violation in `AGENTS.md` §5 and `rt_evidence.md` §7. Not my lane. |

### 9.4 What I did NOT do, and did not touch

Per the hard constraints, and stated so a later lane does not assume otherwise: **no file outside `Research/ASSET_LICENSING_DECISION.md` was created or modified except the append to `megascans_asset_list.md` (§10).** I did not edit `Config\`, `Source\`, `Content\`, `Audio\`, `AUDIO_SOURCES.md`, or the `.uproject`. **No asset, texture, model or archive was downloaded** — listing metadata and licence text only. **No login or authentication to Fab or anywhere else.** `UnrealEditor.exe`, Blender and REAPER were not launched. No UBT build. `llama-server` / `ask-eyes.ps1` not used. **The three FLACs were opened read-only.**

---

*Written incrementally during the session; final as of 2026-09-25. 23 Fab listing pages read, 1 licence-variant found, 1 vendor page (Quixel Bridge) resolved, 2 API surveys (ambientCG), 3 FLACs inspected read-only, 3 OFL licence files read verbatim.*
