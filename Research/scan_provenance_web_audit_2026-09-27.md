# Scan Provenance Web Audit — 2026-09-27

**Scope:** licence verification of photogrammetry / laser-scan asset hosts, for the *Night with Grandpa* art pass
(Soviet-era 1979 park / factory / water tower / grandmother's house).
**Directive under test:** prefer REAL-WORLD SCANS over generated geometry, ZERO PURCHASES, no licence that blocks a commercial game.
**Method:** every verdict below is anchored to a primary licence page that was actually fetched during this run.
Where a host blocked or failed automated retrieval, the claim is marked `UNVERIFIED` rather than guessed.
**Audit was read-only on disk.** Only this file was created. No assets downloaded (one HTTP `HEAD` request was used
to prove anonymous download exposure — headers only, no body, no file written).

**Blocking constraint that drives every verdict below:** *no purchases and no account creation*. Any host that
gates a download behind a login is unusable regardless of how good its licence is.

---

## 1. Verdicts A–H

### A. ambientCG is CC0 1.0, no login, huge PBR + HDRI library — **CONFIRMED**

- **Licence:** Creative Commons **CC0 1.0 Universal**
- **URL read:** https://docs.ambientcg.com/license/
- **Quote:** "All ambientCG assets are provided under the Creative Commons CC0 1.0 Universal License. This applies to the
  downloadable asset files and the material preview renders shown for each asset on the site."
- **Quote (commercial use, explicit):** "You can copy, modify, distribute and perform the assets, even for commercial
  purposes, all without asking permission. **You can include the raw files in your project, for example a video game.**"
- **No login — PROVEN, not assumed.** Anonymous `HEAD https://ambientcg.com/get?file=PavingStones036_1K-JPG.zip`
  returned `STATUS: 200`, `Content-Type: application/zip`, `Content-Length: 9354813` (9.35 MB), matching the 9 MB
  advertised on the asset page. No cookie, no account, no redirect to a login wall.
- **Real scans, not generated.** The asset page for `PavingStones036` carries the field
  **`Technique: Surface Photogrammetry`**. This is the decisive point for the "prefer real scans" directive.

### B. Zenodo hosts photogrammetry with no login, licences vary, frequently CC BY 4.0 — **CONFIRMED**

- **Licence:** per-record. Default is **CC BY 4.0**.
- **URL read:** https://help.zenodo.org/docs/deposit/describe-records/licenses/
- **Quote:** "The license field is a required field. Providing the license for your record is important for other users
  to be able to reuse your upload. **Zenodo defaults to the Creative Commons Attribution 4.0 International (CC-BY) license.**"
- **Quote (variation is real):** "Zenodo relies on the widely used SPDX list of license. **If you cannot find your license
  you can add a custom license.**"
- **Verdict nuance:** CONFIRMED that the default is CC BY 4.0 and that licences are per-record, not blanket.
  CC BY 4.0 *is* commercially usable (attribution required). But there is no blanket guarantee — every record must be
  read individually, and Zenodo is overwhelmingly research point clouds / large geospatial archives, not game-ready meshes.
  **Also note:** the old URL `https://zenodo.org/help/licensing` now returns **404** — Zenodo migrated its docs to `help.zenodo.org`.

### C. Sketchfab requires login for downloads and mixes licences — **PARTIALLY CONFIRMED**

- **Licence mixing — CONFIRMED.** URL read: https://sketchfab.com/blogs/community/an-introduction-to-creative-commons-licenses
- **Quote:** "**CC BY – Attribution (default, always on)** This license is applied by default and cannot be changed…"
- **Quote:** "**CC BY-NC – Non Commercial (optional)** Others cannot use your model commercially."
  plus "**CC BY-ND – No Derivatives (optional)**" and "**CC BY-SA – ShareAlike (optional)**".
- **So the structure is:** CC BY is always present; NC / ND / SA are layered on top at the uploader's discretion.
  The mix is real and an NC-tagged model cannot ship in a commercial game.
- **Login requirement — `UNVERIFIED`.** I could not confirm this from a primary page. The dedicated download page
  `https://sketchfab.com/features/downloads` returns **404**; only a login-page snippet was retrievable. Sketchfab's
  login page copy ("Discover and download thousands of 3D models…", `https://sketchfab.com/login`) is consistent with
  downloads being account-gated, but that is inference, not a primary statement. **Treat as UNVERIFIED — and note that
  under the no-account-creation constraint, Sketchfab is deprioritised regardless of the outcome.**

### D. Open Heritage 3D and CyArk are predominantly CC BY-NC — unusable for a commercial game — **CONFIRMED**

This is the hardest rejection in the audit, because these are the best *subject-matter* matches on the internet
(real LiDAR of real industrial heritage) and they are legally unusable for this project.

- **URL read:** https://openheritage3d.org/about.php
- **Quote (Open Heritage 3D Mission, verbatim):** "Provide open access to 3D cultural heritage datasets for
  **education, research and other non-commercial uses.**"
- **URL read:** https://www.cyark.org/whatwedo/openaccess/
- **Quote (CyArk, verbatim):** "We believe in the value of sharing our data to facilitate broad reuse and unlock its
  full potential for **education, research and other non-commercial purposes.**"
- **Quote (CyArk, on licence variance):** "Datasets are composed of LiDAR scans, photogrammetric imagery and other
  spatial data collected and **are made available for reuse under a set of creative commons license types.**"
- **Verdict:** CONFIRMED. Both platforms state a **non-commercial mission in their own words** — this is not an inference
  from a sample of licences. 587 datasets are listed on the About page; the project-level mission caps them all.
  **REJECT for a commercial game.**

### E. Internet Archive 3D items are often "no known copyright" or NC — **PARTIALLY CONFIRMED (item data UNVERIFIED)**

- **archive.org could not be read.** Three attempts (`archive.org/details/3d_imagery`, `/details/Images3D`,
  `/details/VPmodelcoll`) all **timed out** under both the plain fetcher and the stealthy browser. The host is
  effectively unreachable for automated retrieval from this machine. **Item-level rights statements: `UNVERIFIED`.**
- **What I could verify is the thing that actually matters — what "no known copyright" legally is.**
  URL read: https://rightsstatements.org/page/NKC/1.0/?language=en
- **Quote:** "The organization that has made the Item available reasonably believes that the Item is not restricted by
  copyright or related rights, **but a conclusive determination could not be made.**"
- **Quote (the kill-shot):** "When there is a (non-standard) License or contract that governs re-use of the associated
  Item, this statement only summarizes the effects of some of its terms. **It is not a License, and should not be used to
  license your Work.**"
- **Verdict:** The "no known copyright" framing is real and it is common. But **NKC is a rights *statement*, not a
  licence** — a self-limiting, non-binding institutional opinion. Treating it as public domain is a legal risk, not a
  safe default. For a shippable commercial title, require a real SPDX licence per item, not an NKC badge.

### F. Megascans / Quixel Bridge / Fab free tier is not a blanket CC0 grant — **CONFIRMED**

- **Licence:** **Fab Standard License** (default) + a separate **CC-BY** path for content explicitly marked as such.
  EULA **"Last updated: October 1st, 2024."**
- **URL read:** https://www.fab.com/eula?lang=en
- **Quote (not legally binding, CC0 is not what this is):** "**Fab Standard License** — Note: this summary of license terms
  is for your convenience only and is not legally binding."
- **Quote (Epic account required — CONFIRMED):** Section 8(c) "**Epic Account.** In order to access and download the
  Content, **you must first set up an account with Epic**…"
- **Quote (free tier exists, and is a subset):** Section 1(a) "…may allow you to add Content to your library, either by
  **purchasing the Content or by adding it to your library at no charge**…"
- **Quote (revenue gate on tiers):** Section 2(a) "…you must, upon request, pay Epic the remainder of what you would have
  owed had you purchased a License Tier you are eligible for." — Personal tier requires ≤ **$100,000 USD** gross revenue
  in the digital content industry over 12 months.
- **Quote (some Fab content IS CC-BY):** "**CC-BY (Creative Commons Attribution License)** — The usage is governed by the
  terms of the Creative Commons license."
- **⚠ NUANCE IN YOUR FAVOUR — do not over-reject this one.** Section 4(c): "You may Distribute software applications
  (**such as video games**) that include Content to the general public, whether directly by you or through a distributor
  or publisher." The Fab Standard License **does permit shipping a commercial game.** The blockers are the
  **account requirement** and the fact that it is **not CC0** — not commercial incompatibility.
- **Also binding (Section 6(a)):** Fab Standard Licence content may **not** be combined with GPL, LGPL or **CC-BY-SA** content.

### G. Quaternius is no longer safely describable as CC0 under current terms — **CONFIRMED** (the claim is true)

- **Licence:** **Quaternius Asset License (QAL) v1.0**, "Last updated: 8/28/2026"
- **URL read:** https://quaternius.com/license
- **Quote:** "**Quaternius Asset License (QAL) v1.0** Last updated: 8/28/2026 — In short You can use these assets, free of
  charge, in personal, educational, and **commercial games** and other projects, with no credit required. You just can't
  resell or redistribute the assets themselves as assets."
- **Quote (Section 2 grant):** "we grant you a worldwide, royalty-free, non-exclusive, perpetual license, for personal,
  educational, or commercial purposes… **No attribution is required.**"
- **Quote (Section 3(a) restriction):** "You may not: **Resell or redistribute the Assets themselves.**"
- **Verdict:** CONFIRMED — QAL is **not CC0**. It is a bespoke proprietary licence. But it is
  *commercially permissive for games* with no attribution duty. Usable in a shipped game; **not** safe to call CC0 in docs.

### H. Poly Haven is CC0 for HDRIs and textures, no login — **CONFIRMED**

- **Licence:** **CC0 1.0** (also covers 3D models)
- **URL read:** https://polyhaven.com/license
- **Quote:** "All assets (**HDRIs, textures and 3D models**) on this site are… **Our assets are all licensed as CC0**, which
  is effectively Public Domain even in jurisdictions that do not support the Public Domain."
- **Quote:** "You can use our assets for any purpose, including commercial work. You do not need to give credit or
  attribution… You can redistribute them, share them around, include them when sharing your own work, or even **in a
  product you sell.**"
- **3D models confirmed present, not just HDRIs/textures.** Category index at https://polyhaven.com/models includes
  **"Industrial & Infrastructure."** Enumerated live via `https://api.polyhaven.com/assets?t=models` → **521 models**
  (categories include `industrial,structures,collection: hidden_alley`).
  Note the site URL is `polyhaven.com/models`, **not** `polyhaven.com/3d-models` (which 404s).

### Verdict summary

| # | Claim | Verdict | Licence as read |
|---|---|---|---|
| A | ambientCG CC0 / no login | **CONFIRMED** | CC0 1.0 Universal |
| B | Zenodo no login, varies, often CC BY 4.0 | **CONFIRMED** | per-record, default CC BY 4.0 |
| C | Sketchfab login + mixed licences | **PARTIALLY CONFIRMED** | CC BY always + optional NC/ND/SA |
| D | Open Heritage 3D / CyArk CC BY-NC | **CONFIRMED** | non-commercial mission, stated |
| E | Internet Archive "no known copyright" | **PARTIALLY CONFIRMED** | NKC rights statement ≠ licence |
| F | Fab free tier not CC0, Epic account | **CONFIRMED** | Fab Standard License + CC-BY path |
| G | Quaternius not safely CC0 | **CONFIRMED** | Quaternius Asset License v1.0 |
| H | Poly Haven CC0, no login | **CONFIRMED** | CC0 1.0 |

---

## 2. Task 4 — Anonymous download exposure, tested from this machine

| Host | Login needed? | Evidence | Verdict |
|---|---|---|---|
| **ambientCG** | **NO** | Anonymous `HEAD` on `get?file=PavingStones036_1K-JPG.zip` → `200`, `application/zip`, `9 354 813` bytes | **USABLE** |
| Poly Haven | NO (assumed; site + API reachable anonymously) | `polyhaven.com/license`, `polyhaven.com/models`, `api.polyhaven.com/assets?t=models` all returned data anonymously | **USABLE** |
| Smithsonian 3D | UNKNOWN | `3d.si.edu/collections/openaccesshighlights` returned **"Temporary service interruption"**; `si.edu/openaccess` returned **403** to the plain fetcher and **timed out** under the browser fetcher | `UNVERIFIED` — site down at audit time |
| Internet Archive | UNKNOWN | 3/3 requests **timed out** (`3d_imagery`, `Images3D`, `VPmodelcoll`) | `UNVERIFIED` — host unreachable for automation |
| Fab / Quixel | **YES** | EULA §8(c): "you must first set up an account with Epic" | **BLOCKED** by no-account rule |
| Zenodo | NO for browsing/download; per-record licence | `help.zenodo.org` read; old `zenodo.org/help/licensing` 404s | **USABLE, per-record check** |
| Open Heritage 3D / CyArk | NO (login) | pages read fine | **BLOCKED by licence**, not login |
| Sketchfab | `UNVERIFIED` | download page 404s; only login page reachable | **DEPRIORITISED** |
| Public Domain Review | NO | found via search index; not a 3D-scan host at all | **N/A — see rejects** |

**Verdict: only ambientCG and Poly Haven are both anonymously reachable *and* provably commercially safe.**

---

## 3. Task 2/5 — SHORTLIST: safe to download (no login, no payment, commercial-safe)

| # | Asset / set | Host | Licence | Format / size | Match to project |
|---|---|---|---|---|---|
| 1 | **PavingStones036** *(verified end-to-end)* | ambientCG | **CC0 1.0** | ZIP, 9/32/124/485 MB (1K–8K JPG); PNG 17–839 MB | ★★★★★ **`Technique: Surface Photogrammetry`**; tags `Dark`, `Moss`, `Paving`, `Stone` — wet dark stone park paths, exactly the 1979 wet-park floor. Download proven 200 anon. |
| 2 | **Paving Stones** category | ambientCG | CC0 1.0 | ZIP per asset, sizes on page | ★★★★★ Whole family of real photogrammetry paving; lets you tile a park without visible repetition |
| 3 | **Metal / Onyx** categories | ambientCG | CC0 1.0 | ZIP per asset | ★★★★☆ Rusted / weathered metal — pipes, railings, the factory skin |
| 4 | **Tiles** + **Ground & Sand** categories | ambientCG | CC0 1.0 | ZIP per asset | ★★★★☆ Brick/concrete tile and gritty ground for the factory floor and tower base |
| 5 | **Rocks / Ice & Snow / Borkum scans** | ambientCG | CC0 1.0 | ZIP per asset | ★★★☆☆ Wet rubble, kerbstones, overgrowth for the park edges |
| 6 | **HDRIs** (all) | Poly Haven | **CC0 1.0** | HDR, no login | ★★★★★ Overcast night IBL — the only thing that sells "wet" convincingly under a 5080/3070 |
| 7 | **Textures** (all) | Poly Haven | CC0 1.0 | PNG/EXR, no login | ★★★★☆ Clean, engine-ready PBR; pairs with Substrate (`r.Substrate=True`) |
| 8 | **Industrial & Infrastructure** models | Poly Haven | CC0 1.0 | glTF/FBX/Blend via 521-model index | ★★★☆☆ Some genuinely useful structure; **mostly not photogrammetry** — hand/semi-procedural |
| 9 | Smithsonian open-access 3D (**CC0 only**) | Smithsonian | CC0 where marked, free | GLB/OBJ | ★★☆☆☆ Real photogrammetry and truly CC0 — but subjects are museum/anthro objects, **not Soviet industry**. `UNVERIFIED` this run (site down) |
| 10 | Sketchfab models filtered to **CC BY** (no NC/ND/SA) | Sketchfab | CC BY 4.0 | GLB/GLTF/USDZ | ★★★★★ **Best subject match of all** (industrial ruins, Soviet interiors) — but `UNVERIFIED` login + per-uploader licence. Conditional; do not rely on it |

AmbientCG short-URL pattern, as documented by ambientCG itself: `https://ambientcg.com/a/<id>`
(example `https://ambientcg.com/a/PavingStones036`), from https://docs.ambientcg.com/license/

---

## 4. Task 2/5 — REJECTED (with reason)

| Host / source | Reason | Evidence |
|---|---|---|
| **Open Heritage 3D** | Mission is **non-commercial**. Best real LiDAR on the open web, legally unusable in a shipped game | openheritage3d.org/about.php — "education, research and other non-commercial uses" |
| **CyArk** | Same — "education, research and other non-commercial purposes" | cyark.org/whatwedo/openaccess/ |
| **Megascans / Quixel Bridge / Fab** | **Epic account mandatory** (EULA §8(c)) + Fab Standard License, **not CC0**; free tier is a subset; $100k revenue gate on Personal tier. *Commercially shippable in a game (§4(c)) — rejected on the no-account rule and the 26.09 "no licence to read after insertion" rule, not on commercial terms* | fab.com/eula?lang=en |
| **Public Domain Review** | **Not a 3D-scan host.** Curated public-domain *images* and essays. Zero photogrammetry meshes. Irrelevant to the scan directive | surfaced only as an image-licence guide |
| **Internet Archive 3D** | `UNVERIFIED` (3/3 timeouts). Even where readable, rights are **NKC = "no known copyright", which is a rights statement and explicitly "not a License"**, with "a conclusive determination could not be made" | rightsstatements.org/page/NKC/1.0/ |
| **Zenodo — generic photogrammetry** | Per-record licence, no blanket guarantee; overwhelmingly research point clouds and multi-GB geospatial archives, not game-ready meshes. Not rejected, **deprioritised** | help.zenodo.org/docs/deposit/describe-records/licenses/ |
| **Smithsonian non-CC0 subset** | Only the **CC0-marked** 3D objects are safe; the rest carry mixed rights. Must filter per item | si.edu open-access copy (search index; direct read 403) |
| **Quaternius** | Rejected **as a CC0 claim**, not as a usable source. QAL v1.0 is bespoke and forbids asset redistribution. Still fine to *use* in a game with no attribution | quaternius.com/license |
| **Sketchfab NC/ND/SA models** | NC blocks commercial shipping; **ND blocks modification** (you cannot rig, optimise or retopologise a scan) — fatal for a game asset | sketchfab.com CC licences blog |

---

## 5. Blunt bottom line

1. **There is no free, no-login, commercial-safe, real-photogrammetry source for Soviet industrial exteriors.** Not one.
   The two hosts that clear the licence bar (ambientCG, Poly Haven) deliver **surfaces and IBL**, not industrial
   architecture. The hosts with the industrial LiDAR (Open Heritage 3D, CyArk) are non-commercial by their own mission.
   That gap is a fact, not a research failure.
2. **The best available recipe is asymmetric:** take *real scanned surfaces* for everything the camera gets close to
   (paving, brick, rusted metal, wet ground) from **ambientCG**, take **Poly Haven HDRIs** for the wet-night lighting,
   and **build the industrial architecture as geometry.** This satisfies "prefer real scans" for ~all of the screen
   area the player actually looks at, while acknowledging the silhouettes are authored.
3. **Do not spend project time on Sketchfab without a licence audit per model.** ND alone kills it for a game, and the
   login requirement violates the current constraint.
4. **Three hosts were unreachable this run** (Smithsonian 3D down, Internet Archive timing out, Zenodo's old licence
   URL 404). Those are `UNVERIFIED`, not cleared. Re-run before relying on them.

## 6. Provenance of this audit

- All 8 licence verdicts above come from a page fetched during this run, quoted verbatim.
- ambientCG's anonymous-download claim is backed by a live `HEAD` response captured above (headers only, no asset body).
- Claims I could **not** ground in a fetched page are labelled `UNVERIFIED` and are excluded from the shortlist's
  "verified" tier. Per project rule: *unproven = explicitly unproven, never "probably fine".*
- No file in `E:\GNight` was modified. No UE editor / MCP :8000 contact. No assets downloaded. No accounts created.
