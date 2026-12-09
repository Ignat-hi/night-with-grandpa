# Licensing and provenance

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> Related: [`known-false-claims.md`](known-false-claims.md) · [`audio-and-music.md`](audio-and-music.md)
>
> **✅ TRUTH PASS 2026-12-09 (lane docs-topic-licensing, w19).** Every number below was re-measured
> from a file read this session; stale values are kept beside their corrections. What moved since
> the 2026-12-08 pass: `Content/` is **684** `.uasset` (was **672** at the 12-08 15:14 reading; the
> +12 are 3 carousel SFX, 4 new MetaSounds, 3 lossy carousel twins and 2 `GN_Character` assets);
> the VoxCPM2 voice licence is **read and verified** (Apache-2.0, HF revision pinned) so the
> "unread licence" row is corrected; and the shipped audio tree is **`Mastered_dcfix`** —
> `Mastered_714` is **not shipped** (155/155 mono, mono-folds all 12 music cues). Receipt:
> `_staging/roadmap/w19_docs_topic_licensing_receipt.md`.

## 0. 📌 The distribution decision — for friends, not commercially shipped

**Stated by the owner, 2026-09-28** — verified 2026-12-09 in `README.md:433` and `:1942`
(*"Личный проект для друзей, не коммерческий релиз"*, LO, 2026-09-28) and in
`Research/DOCS_TRUTH_AUDIT.md:30`. The `_staging/roadmap/owner_rulings_2026-12-08.md` file has no
distribution row. This changes what is a blocker and what is merely noted, so it is recorded first.

**What it unblocks, corrected 2026-12-09:** the voice gate is **not** a licence blocker. The 44
voice files are **VoxCPM2 / Apache-2.0** — primary source the `huggingface.co/openbmb/VoxCPM2`
model card (front matter `license: apache-2.0`; closing line "Released under the Apache-2.0
license, free for commercial use"), HF revision pinned
`32279effe8c19989596f05d353d1447f51d9e915`, `model.safetensors` SHA256 `f7f964cf…`; **43 VoxCPM2
+ 1 procedural**, and **0/44 live files match the archived XTTS baseline** (`AUDIO_SOURCES.md`
§"CORRECTION 2026-09-30"). The model licence covers the model and its outputs. The named residual
is the **voice identity** cloned from Silero reference audio (**CC BY-NC-SA 4.0**), which
Apache-2.0 does not obviously relicense — recorded as **YES\***, an owner decision, not an
agent's. The superseded XTTS-era pack lives in
`Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/` (44 files) and is **not on the playback
path**.

> ⛔ **RETRACTED 2026-09-30 — the CPML citation under this gate is void.** The 44 files are
> **VoxCPM2, not XTTS-v2** (SHA256). The "CPML = NON-COMMERCIAL" verdict was read off the
> `huggingface.co/coqui/XTTS-v2` model card — **a card for software that did not produce these
> files.** So the *reason* this row was a blocker was unverified, and the row's status
> (`🟡 usable for friends`) rested on nothing established.
>
> **The conclusion was right and the argument was not — and the argument has since been fixed.**
> ✅ **RESOLVED:** the real VoxCPM2 licence was read (`AUDIO_SOURCES.md`, 2026-09-30 correction)
> and is **Apache-2.0**, so the voice pack is licence-clear with the Silero voice-identity
> residual above. This retraction stays as history: it is why the row had to be re-derived rather
> than inherited. Silero's CC BY-NC-SA 4.0 is unaffected and still stands.

> ⚠ **This is a change of gate, not a blanket clearance.** `AUDIO_SOURCES.md` (155 897 B,
> re-measured 2026-12-09) records **51 sources — 44 YES\*, 7 NO, 0 unclassified**; the 7 NO are the
> 4 Sangam tracks and the 3 untagged rain beds, and all 3 rain beds have a replacement selected
> (**pending owner approval** — nothing under `Audio/` has moved). None of the 7 is in a shipped
> class. The shipped classes are clear: 52 project-synthesised SFX, 12 ACE-Step MIT music cues, 44
> VoxCPM2 Apache-2.0 voice lines, ambientCG / Poly Haven CC0, own meshes, and the AI-generated face
> under owner ruling #4.

**What it does NOT unblock:**

| Item | Why it survives the change |
|---|---|
| **The 4 `Sangam` tracks** | A commercial album. Handing a friend's copy around is still redistributing a paid commercial release, and the project rule is **purchases are forbidden**. Status stays **`NO` / DO NOT SHIP**. They are quarantined in `Audio/QUARANTINE_NONSHIPPABLE\` and **must not be in the git repo either — the repo is shared** |
| **`antag.png`** | Never a licensing-class question at all — ✅ **CLOSED 2026-12-08 as AI-generated** (owner ruling #4). See §4 |
| The 3 rain/puddle FLACs | **REPLACEMENT SELECTED, pending owner approval** — no provenance, not a licence gate |

## 1. Asset-by-asset provenance

| Asset | Source | Licence | Status |
|---|---|---|---|
| **Face texture `antag.png`** (1080×1080) | local file `E:\GNight\antag.png` (+ 11 derivatives in `Art/WIP/`) | **AI-generated** (owner ruling #4, 2026-12-08) | ✅ **CLOSED 2026-12-08 — not a photo of a real person; ships as-is.** Historical record kept in §4: ⛔ ~~UNRESOLVED~~ |
| 44 voice lines — **VoxCPM2, not XTTS-v2** (SHA256) | generated locally, `Audio/Voice/` | **VoxCPM2 / Apache-2.0** — `huggingface.co/openbmb/VoxCPM2` card, revision pinned `32279effe8c19989596f05d353d1447f51d9e915`; 43 VoxCPM2 + 1 procedural, 0/44 match the archived XTTS baseline. Residual: the **voice identity** cloned from Silero (**CC BY-NC-SA 4.0**) — `YES*` | ✅ **model and outputs are commercially clear.** The XTTS archive is superseded, not on the playback path. ⚠ The Silero voice-identity residual is an owner decision, not settled by Apache-2.0 |
| **52 synthesised SFX** | `_staging/audio/gen_audio.py` (49) + `.tools/audio/sfx2_gen.py` (3 carousel: `Carousel_Running` / `Carousel_SpinUp` / `Carousel_Stop`), `Content/Audio/SFX/` | **own generation, licence-clean** — arithmetic synthesis, not one sample, not one download | ✅ clears the licence blocker (but a stopgap, not a master). ⚠ `AUDIO_SOURCES.md:357-359` still reads `CANDIDATE — not imported, not approved` although w18 E8 imported the three on 2026-12-09; flipping the status is the owner's listening decision |
| **12 music cues** | ACE-Step 1.5 (MIT), `Content/Audio/Music/` | **MIT** — code commit `ca1e85f…`, HF weights `cardData.license = mit` (`Research/music_generation_2026-09-28.md` §5) | ✅ **commercially clean, attribution = MIT notice.** Shipped masters are `Audio/Mastered_dcfix`; **`Mastered_714` is NOT shipped** — **155/155 files mono**, and it mono-folds all 12 stereo cues (`_staging/W6_RECEIPT.md:28-30`) |
| **4 REAPER masters** (7.1/5.1/2.0/binaural) | `Audio/Rendered/`, mix of 49 synthesised + 44 voice (the pre-carousel master set) | own generation | ✅ clean on licence, ⚠ not on quality |
| **Grandpa (endoskeleton)** | Blender, `Art/WIP/GN_Endo_v44.blend` → FBX → `GN_Grandpa.uasset` | own work | ✅ own |
| Hero props (carousel, kiosk, water tower, flat, door, peephole, well) | bespoke | own work | ✅ own |
| Rain / downpour / puddles (3 FLAC) | `Audio/Raw/` | **not confirmed** — `VORBIS_COMMENT` holds only the libFLAC vendor line | ⚠ **REPLACEMENT SELECTED, pending owner approval** — nothing under `Audio/` has moved or been re-rendered, so the project file is still the untagged one. The old "CC BY-NC 3.0 / CC BY-SA 3.0 / PD" is confirmed by nothing on disk |
| **`Sangam — Swallowed Into The Abyss`** (4 tracks) | commercial album | **commercial** | ⛔ **`NO` — DO NOT SHIP** |
| Quixel Megascans / Megaplants (~150 items) | NVIDIA Fab, seller *Quixel Megascans* (`o-cbf5bbfdb340d6a839b5520cb31328`) | **Fab Standard License, not CC0** — summary read 2026-12-08: commercial distribution of projects permitted, no attribution, standalone redistribution prohibited; legacy (Bridge) = **Epic Content License, plan-dependent**, no-plan = evaluation-only | ✅ **licence read and cleared for a future insertion; ⛔ still violates the project's no-login acquisition rule (policy, not licence), and 0 are shipped: the 684 `.uasset` contain no Megascans.** History: ~~licence UNVERIFIED + violates the no-login rule~~ |
| Third-party Fab assets (17 sellers) | NVIDIA Fab | **per-listing, not per-seller** — 3 of 17 re-verified 2026-12-08 = **Standard License** (LineKotsi, JamyzGenius, matousekfoto); 1 adjacent listing (Stone Material) = **CC BY 4.0**, not shipped; 13 unread | ⚠ **13 UNVERIFIED; 0 shipped.** Read each listing's `License terms` before insertion; record URL + exact string + date |

**What the 4 Sangam files actually say**, verbatim: `TITLE=Inclement (Intro)`, `ARTIST=Sangam`,
`DATE=2018`, `COMMENT=Visit https://geometriclullaby.bandcamp.com`, `ALBUM=Swallowed Into The
Abyss`, `TRACKNUMBER=1`, `ALBUMARTIST=Sangam`, plus a FLAC `PICTURE` block type=3 (cover front),
image/jpeg 700×700, 167 014 bytes — i.e. retail cover art. The tags name only "Sangam" as
artist and album artist and carry a Bandcamp storefront URL, which is the signature of a paid
commercial release. **The performing band's identity is not stated in the file and is
deliberately left unclaimed** — `[BAND IDENTITY UNVERIFIED - not asserted]`. Whatever the band's
name, no licence grants us any right, the GDD's "Tidal lossless" provenance is false, and the
zero-purchase rule is violated outright.

**They have been replaced.** `Research/music_generation_2026-09-28.md` §5 delivers 12 MIT cues
that replace the quarantined material for the music slot — actual composed material rather than
a drone, and a cleaner answer than the "commission-free procedural score" fallback the registry
had suggested.

## 2. Host licence verdicts — eleven, each from a primary source

| Host | Licence **as read** | Login? | Verdict for us |
|---|---|---|---|
| **ambientCG** | **CC0 1.0 Universal.** *"All ambientCG assets are provided under the Creative Commons CC0 1.0 Universal License"*; *"You can include the raw files in your project, for example a video game."* | **NO — proven, not assumed.** Anonymous `HEAD` on `get?file=PavingStones036_1K-JPG.zip` → `200`, `application/zip`, `9 354 813` B | ✅ **primary surface source** |
| **Poly Haven** | **CC0 1.0** for HDRIs, textures **and 3D models** (521 models via `api.polyhaven.com/assets?t=models`, `industrial` category present) | NO | ✅ **primary prop source** (⚠ they are **authored, not scanned**) |
| **Zenodo** | **per record**, default **CC BY 4.0** | NO | 🟡 per-record only; mostly research point clouds, not game meshes |
| **Sketchfab** | **mixed**: CC BY always, plus optional NC / ND / SA. CC BY is the default and cannot be removed | ⚠ **download is `HTTP 401` anonymously**, while the search API returns 200 | ❌ NC blocks sale, **ND blocks modification** (cannot rig or retopologise a scan) |
| **Open Heritage 3D** (587 sets) | **non-commercial in its own mission:** *"…for education, research and other non-commercial uses"* | NO | ❌ **rejected on licence.** The best real LiDAR on the open web, and legally dead |
| **CyArk** | the same: *"…for education, research and other non-commercial purposes"* | NO | ❌ **rejected on licence** |
| **Internet Archive** | *"no known copyright" (NKC) is **not a licence**.* *"It is not a License, and should not be used to license your Work"*; *"a conclusive determination could not be made"* | ⚠ host **unreachable** for automation (3/3 timeouts) | ❌ a rights assertion is not a licence; institutional opinion, not permission |
| **Megascans / Quixel Bridge / Fab** | **Fab Standard License** — summary re-read 2026-12-08 at `fab.com/eula`: *"Use the assets commercially or privately"*, *"Commercially distribute your Projects with the Fab assets incorporated into it"*, *"You are not required to give credit"*, *"You may not: Resell or redistribute the asset for free on a standalone basis"*. ⚠ **The full binding text is not served below the summary** — UNVERIFIED (full text). Legacy path = **Epic Content License**, plan-dependent (`Free Assets — no plan` = evaluation-only, DO-NOT-SHIP). §8(c): *"you must first set up an account with Epic"* | **YES, mandatory** | ⚠ **rejected as an acquisition policy (no-login rule), not as a licence doubt** — the licence *permits* shipping a commercial game without attribution, and since **2026-11-05** the library is free again on Fab. **Free ≠ CC0**; **0 Megascans assets are shipped** |
| **Quaternius** | Quaternius Asset License (QAL) v1.0 (2026-08-28) — bespoke, **not CC0**. Permits commercial games without attribution, **prohibits reselling the assets themselves** | NO | 🟡 usable, **but must not be called CC0** |
| **ShareTextures** | "Custom CC0" with two clauses: **redistribution prohibited** and **automated downloads prohibited** | NO | ❌ not real CC0; fine by hand, wrong for a pipeline |
| **NASA 3D** | ⚠ **UNVERIFIED** — the repository declares NASA Open Source Agreement 1.3, which is **not** public domain | NO | ❌ wrong subject matter (space) anyway |

### 2.1 ⛔ The headline, which is a fact about the world, not a research failure

> **There is no free, login-free, commercially-safe source of real photogrammetry of Soviet
> industry. Not one.**

The two hosts that clear the licence bar (ambientCG, Poly Haven) give **surfaces and IBL** — not
industrial architecture. The two hosts that hold industrial LiDAR (Open Heritage 3D, CyArk) state
a **non-commercial mission in their own words**. Sketchfab returns `401` on anonymous download and
its CC0 corpus returns **0 results** for `industrial+rust`, `park+bench`, `brick+wall+scan`,
`streetlamp`, `ussr`. Russian open-data portals: `opendata.gov.ru` — **DNS does not resolve**;
`data.gov.ru` returns 200 and contains **tabular data only**. **Checked against eight hosts.**

## 3. The Megascans finding that has to reach the owner

The agent who wrote `Research/megascans_asset_list.md` (re-measured 2026-12-09: **85 336 B, 628
lines, 281 table rows**; the 75 138 B / 528 / 239 figures were the pre-addendum snapshot)
confirmed the **free** status of every asset and honestly recorded that it **never opened a
single licence string**. Its own §11.1: *"No asset is license-cleared yet."* — now annotated as
**WRONG** by the file's own addendum at `:541`, because the licences were read on 2026-12-08
(§3.1). §11.2: *"The Quixel Bridge free tier was not verified. `quixel.com/megascans/` returned
HTTP 200 with an empty body."* §11.4: `Modular Industrial Catwalk Kit [Free]` is 2.6★/19 — the
worst listing in the list, and a candidate for the Tower's load-bearing structure. §0.1:
Megascans moved to Fab and is **not uniformly free** — paid items at 5,21 € exist on the Quixel
seller. Megaplants is free.

**How it is reflected now:** Quixel and third-party rows are marked
`LICENSE UNVERIFIED — remove before any distribution`, **not** "free for UE projects" — which is
what the old README claimed and was false.

**Recommendation:** take **ambientCG CC0** as the primary surface source, not Megascans.
**Free ≠ redistributable, and at Fab it is also login-gated.**

### 3.1 ✅ Read 2026-12-08 — the finder's gap is closed, and the answer splits in two

Read-only web lane (`_staging/roadmap/w17_licences_receipt.md`; every fetch dated 2026-12-08, primary
sources):

1. **Fab Standard License summary read** at `https://www.fab.com/eula` — permits commercial/private
   use, modification, **commercial distribution of projects with the assets embedded**, and states
   **no attribution required**; the one prohibition is standalone resale/redistribution. ⚠ The page
   promises the full text "below" and **serves none** — the binding text is still read by nobody;
   recorded UNVERIFIED, not a blocker. The project's "for friends" distribution is strictly narrower
   than the commercial right granted.
2. **Fab-era Megascans**: Epic staff posts (11 Dec 2024, 22 Nov 2024) name the Fab Standard License
   for Fab claims, and Quixel's own news (**2026-11-05**) makes the full library **free again** —
   *"You keep your license"* for prior purchases.
3. **Legacy (Bridge/Quixel) = Epic Content License**, and the Megascans Addendum makes it
   **plan-dependent**: Personal / Indie / UE plan all SHIP-OK for this project;
   **"Free Assets — no plan" is evaluation-only → DO-NOT-SHIP**.
4. **The licence question and the acquisition policy are now separate rows.** The licence permits
   distribution; the project's **no-login rule is a procurement policy** and still blocks acquiring
   from Fab. Neither is a doubt about the other.
5. **The shipped tree is not affected at all** — see §6 (684 `.uasset` at the 2026-12-09
   re-count, zero Fab/Megascans strings).

## 4. ✅ `antag.png` — CLOSED 2026-12-08 by owner ruling #4; the analysis below is kept as history

> **Owner ruling #4 (2026-12-08): the face image is CREATED / AI-GENERATED — a generated asset, not
> a photograph of a real person.** The provenance register records "AI-generated"; the face ships
> as-is; **no consent/ownership question remains**. What follows was written under the opposite
> premise and is preserved as a retraction, not deleted — it is the reason the ruling mattered.

### 4.0 Historical record — ⛔ `antag.png` was treated as an unattributed photograph

> The old README row read: *"local LO file, `E:\GNight\antag.png` — own work"*. **That is not
> provenance, it is an assumption, and it is more dangerous than a missing row.**

`E:\GNight\antag.png` exists (verified by search, 1080×1080, plus 11 derivatives in `Art/WIP/`).
It is **an unattributed photograph of an identifiable private person.** It produces
`GN_Face` / `antag_face_4k` — **the antagonist's face**, the game's calling card, and **the one
asset in the project that cannot be replaced if its use is unlawful.**

**What is needed from LO: where the file came from and on what basis it is used.** Own work,
generated, or photographed with the subject's consent — three different answers and three
different obligations.

**Until that answer exists, the face cannot be distributed in any form.** Note that the
"for friends" decision does **not** help here: this is not a commercial-use question, it is a
**right-to-be-photographed** question, and a private distribution to friends is still a
distribution of a real person's face without their consent.

Related, and a separate loose end (not a rights question): the derived texture work reached
**v45** (`antag_face_4k_v45eyes.png`, `antag_eye_mask_1024_v45.png`) while the last saved `.blend`
is **v44**.

## 5. The ready-to-paste "Asset credits" block

The project synthesises 52 clips and 12 music cues itself, uses 44 voice lines under **VoxCPM2
Apache-2.0** (model and outputs; residual = the Silero-cloned voice identity, `YES*`), and ships
ambientCG / Poly Haven CC0 surfaces and models. **There is no birch anywhere** — measured
2026-10-01: no asset under `Content/`, and `anything_named_birch: []` in
`_staging/park_census.json` — so the 5-CC-BY-birch line and the Sketchfab `HTTP 401` login
question are **moot**; the park's trees are Poly Haven + ambientCG, both free. The 8 CC BY Zenodo
entries and the Objaverse set are **prospective credits, not shipped assets**. `by-nc` /
`by-nc-sa` / `by-sa` from Objaverse (11.1% of the corpus) are **excluded permanently** — they
would do to 3D art exactly what an unresolved voice licence would have done to sound: **make the
project unshippable.**

The block to copy — for any prospective CC BY insertion, **none shipped today** — is
`Research/birch_and_final_manifest_2026-09-27.md` §7.3. Each CC BY row there has a Title, Author,
source URL, licence URL, and a **mandatory `Modified:` line** that must be filled in honestly
before shipping — truncation, rescaling, retopology and retexturing **are modification** under
CC BY 4.0 §3(a). ⚠ **Not one mesh has been inspected with eyes**, so there is currently nothing to
put in those lines.

**9 of 9 Objaverse entries re-verified byte-for-byte**, licences and authors unchanged, all
`access_right=open`: eight `cc-by-4.0` plus one `cc-zero` (`21293001`, WirtualneMuzeaMalopolski)
— **the only CC0 in the set, and therefore the only one with no attribution obligation.**
⚠ `21569977` has **three** `.glb` variants and a naive "first uncompressed" filter grabs the
wrong one: primary 4 748 268 B / compressed 921 248 B. Real Zenodo limit:
`x-ratelimit-limit: 133`, decreasing — budget ≤120 per window.

**Fonts** (if any ship): PT Sans and Playfair Display are OFL; Golos Text declares none. From
`Research/ASSET_LICENSING_DECISION.md:343-345`.

## 6. Standing project rules on assets

- **Purchases are forbidden.** Free / repack sources only (fmhy.net, Reddit megathreads), with
  provenance recorded. **A free giveaway under a marketplace EULA is still a licence** — read it
  *before* inserting the asset, not after.
- **No logins without the owner's say-so.** Sketchfab returns `HTTP 401` anonymously. One free
  account would unblock the birches. **That decision is LO's, not an agent's.**
  ✅ **MOOT, measured 2026-10-01: there is no birch** — no asset under `Content\`, no actor in
  `L_ParkNight` (`_staging/park_census.json`, `anything_named_birch` empty). The park's trees are
  Poly Haven + ambientCG, both free. The rule stands for any *future* login need; nothing in the
  park currently requires one.
- **KayKit on GitHub is `UNVERIFIED` at repo level** — 10 public repos, anonymous, no token, and
  **`license.spdx_id = NOASSERTION` on all 10.** The itch.io pages say CC0; the repos carry no
  machine-detectable licence. Clone-able with zero credentials, but **do not log it as CC0 on
  GitHub's word alone.**
- **A missing licence line is not a neutral gap.** It is an unresolved question, and the row does
  not enter a build until it is resolved.
- **Separate the licence from the acquisition policy** (added 2026-12-08, `w17_licences_receipt.md`
  §10). "The licence permits it" and "our rules let us acquire it" are two different sentences; a
  row that conflates them reads as a licence doubt when it is a procurement decision, and vice
  versa.

### 6.1 The shipped tree, measured 2026-12-09 — CC0 / own work / MIT / Apache-2.0

`Content/` = **684 `.uasset`** (re-measured 2026-12-09; the **672** in `docs/ROADMAP.md:453` and
`_staging/roadmap/w17_licences_receipt.md:14` was the 2026-12-08 15:14 reading). Breakdown now:
Art 482 · Audio 85 · `Audio_Lossy` 64 · `GN_Character` 29 · `GrandpaNight` 7 (Cutscenes 3 +
PhysicalMaterials 4) · `GN_Debug` 6 · `TempW35*` 11. The **+12** are 3 carousel SFX, 4 new
MetaSounds, 3 lossy carousel twins, and 2 `GN_Character` assets (`GN_TurnHeadBack`,
`GN_Grandpa_v43_PhysicsAsset`). Every shipped class resolves to **ambientCG (CC0 1.0**, re-read
live**)**, **Poly Haven (CC0**, re-read live**)**, own/generated work (52 SFX, 12 MIT music cues,
Blender-authored meshes, VoxCPM2 voice under Apache-2.0), or `antag_face_*` under owner ruling
#4. A byte sweep re-run 2026-12-09 across `Content/` for `Quixel|Megascans` and the 17
third-party seller names returns **0 files** for every name of four or more characters; the sole
hit is the 3-letter `EFX`, **33 byte sequences in 28 texture/mesh payloads**, proven chance (high-entropy
neighbours; the UE FString-framed check `\x03\x00\x00\x00EFX\x00` = **0 files**). Verdict:
**0 Fab assets, 0 third-party-seller assets, 0 attribution obligations, 0 DO-NOT-SHIP.**

**The 2026-12-08 w17 materials ingest introduced no new licence.** It repointed **47/47 meshes**
(69 actor-slots) at existing project materials, reported `slots on a /Engine/ material : 0
(none)`, and its receipt names no new external source — the only third-party assets it names are
Poly Haven kit-prop meshes already covered by the Poly Haven CC0 row
(`_staging/roadmap/w17_materials_receipt.md` §4-§5).

**The compliant procedure for any future insertion** (from the same receipt §3.3): record the exact
rendered **`License terms`** string (English locale), the **listing URL**, seller, asset title and
**fetch date**; record free/paid and the Epic account; for anything that is not `Standard License`,
record the specific licence — and for **CC BY**, creator, licence URL and a **"changes made"**
statement, with the credit landing in the shipped credits UI. ⚠ A **public** repo with raw Fab assets
is standalone redistribution, which the EULA forbids; repo visibility is `UNVERIFIED` and moot while
`Content/` is CC0-only.

**The provenance registry:** `E:\GNight\AUDIO_SOURCES.md` (re-measured 2026-12-09: **155 897 B**,
mtime 2026-12-09 00:56; first committed 2026-09-28 `2857d31` — the 54 324 B / 2026-09-25 21:43
line was the early skeleton) — **51 sources: 44 YES\*, 7 NO (3 of them replacement-selected,
pending owner approval), 0 unclassified**, plus machine data `Audio\audio_audit.json` and the
scripts under `.tools\audio\`.
