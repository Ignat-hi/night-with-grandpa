# Licensing and provenance

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> Related: [`known-false-claims.md`](known-false-claims.md) · [`audio-and-music.md`](audio-and-music.md)

## 0. 📌 The distribution decision — for friends, not commercially shipped

**Stated by the owner, 2026-09-28.** This changes what is a blocker and what is merely noted, so
it is recorded first.

**What it unblocks:** under a non-commercial distribution, the **44 voice lines and the Silero
fallback (CC BY-NC-SA 4.0) become usable**, provided attribution is given. Those were previously
written up as hard *release* blockers on the grounds that the project could not be sold. It still
cannot be sold without replacing them — **that fact is unchanged** — but selling is no longer the
goal, so it is no longer the gate.

> ⛔ **RETRACTED 2026-09-30 — the CPML citation under this gate is void.** The 44 files are
> **VoxCPM2, not XTTS-v2** (SHA256). The "CPML = NON-COMMERCIAL" verdict was read off the
> `huggingface.co/coqui/XTTS-v2` model card — **a card for software that did not produce these
> files.** So the *reason* this row was a blocker is unverified, and the row's status
> (`🟡 usable for friends`) now rests on nothing established.
>
> **The conclusion may still be right. The argument is not.** The correct move is to read the
> real VoxCPM2 licence and rewrite this row from it. Until someone does, **this file does not
> clear the voice pack for distribution** — the previous text did not clear it either, it just
> gave a reason that turned out to be attached to the wrong model. Silero's CC BY-NC-SA 4.0 is
> unaffected and still stands.

> ⚠ **This is a change of gate, not a change of licence.** Do not read this as a clearance.
> `AUDIO_SOURCES.md` still records the voice pack as **44 YES / 4 NO / 3 REPLACE**, and the
> honest statement remains: **not one audio source in this project is clear for a commercial
> release.**

**What it does NOT unblock:**

| Item | Why it survives the change |
|---|---|
| **The 4 `Sangam` tracks** | A commercial album. Handing a friend's copy around is still redistributing a paid commercial release, and the project rule is **purchases are forbidden**. Status stays **`NO` / DO NOT SHIP**. They are quarantined in `Audio/QUARANTINE_NONSHIPPABLE\` and **must not be in the git repo either — the repo is shared** |
| **`antag.png`** | Never a licensing-class question at all. See §4 |
| The 3 rain/puddle FLACs | `REPLACE` — no provenance, not a licence gate |

## 1. Asset-by-asset provenance

| Asset | Source | Licence | Status |
|---|---|---|---|
| **Face texture `antag.png`** (1080×1080) | local file `E:\GNight\antag.png` (+ 11 derivatives in `Art/WIP/`) | **AI-generated** (owner ruling #4, 2026-12-08) | ✅ **CLOSED 2026-12-08 — not a photo of a real person; ships as-is.** Historical record kept in §4: ⛔ ~~UNRESOLVED~~ |
| 44 voice lines — ⛔ **VoxCPM2, not XTTS-v2** (SHA256) | generated locally, `Audio/Voice/` | **⛔ UNVERIFIED — the `coqui/XTTS-v2` CPML verdict does not apply** (wrong model); the real VoxCPM2 licence is unread. Silero fallback = **CC BY-NC-SA 4.0** | ⛔ **re-verify before distributing**; no longer a *stated* commercial blocker — now an *unmeasured* one, which is worse |
| **49 synthesised SFX** | `_staging/audio/gen_audio.py`, `Audio/Generated/` | **own generation, licence-clean** — not one sample, not one download | ✅ clears the licence blocker (but a stopgap, not a master) |
| **12 music cues** | ACE-Step 1.5 (MIT), `Audio/Music/` | **MIT** | ✅ **commercially clean, attribution = MIT notice** |
| **4 REAPER masters** (7.1/5.1/2.0/binaural) | `Audio/Rendered/`, mix of 49 synthesised + 44 voice | own generation | ✅ clean on licence, ⚠ not on quality |
| **Grandpa (endoskeleton)** | Blender, `Art/WIP/GN_Endo_v44.blend` → FBX → `GN_Grandpa.uasset` | own work | ✅ own |
| Hero props (carousel, kiosk, water tower, flat, door, peephole, well) | bespoke | own work | ✅ own |
| Rain / downpour / puddles (3 FLAC) | `Audio/Raw/` | **not confirmed** — `VORBIS_COMMENT` holds only the libFLAC vendor line | ⚠ **REPLACE.** The old "CC BY-NC 3.0 / CC BY-SA 3.0 / PD" is confirmed by nothing on disk |
| **`Sangam — Swallowed Into The Abyss`** (4 tracks) | commercial album | **commercial** | ⛔ **`NO` — DO NOT SHIP** |
| Quixel Megascans / Megaplants (~150 items) | NVIDIA Fab, seller *Quixel Megascans* (`o-cbf5bbfdb340d6a839b5520cb31328`) | **Fab Standard License, not CC0** — summary read 2026-12-08: commercial distribution of projects permitted, no attribution, standalone redistribution prohibited; legacy (Bridge) = **Epic Content License, plan-dependent**, no-plan = evaluation-only | ✅ **licence read and cleared for a future insertion; ⛔ still violates the project's no-login acquisition rule (policy, not licence), and 0 are shipped: the 672 `.uasset` contain no Megascans.** History: ~~licence UNVERIFIED + violates the no-login rule~~ |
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

## 2. Host licence verdicts — eight, each from a primary source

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

The agent who wrote `Research/megascans_asset_list.md` (75 138 B, 528 lines, 239 of them table
rows — a lane that closed after dying four times) confirmed the **free** status of every asset and
honestly recorded that it **never opened a single licence string**. Its own §11.1:
*"No asset is license-cleared yet."* §11.2: *"The Quixel Bridge free tier was not verified.
`quixel.com/megascans/` returned HTTP 200 with an empty body."* §11.4: `Modular Industrial
Catwalk Kit [Free]` is 2.6★/19 — the worst listing in the list, and a candidate for the
Tower's load-bearing structure. §0.1: Megascans moved to Fab and is **not uniformly free** — paid
items at 5,21 € exist on the Quixel seller. Megaplants is free.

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
5. **The shipped tree is not affected at all** — see §6 (672 `.uasset`, zero Fab/Megascans strings).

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

Related and also unresolved: the derived texture work reached **v45**
(`antag_face_4k_v45eyes.png`, `antag_eye_mask_1024_v45.png`) while the last saved `.blend` is
**v44**.

## 5. The ready-to-paste "Asset credits" block

The project synthesises 49 clips and 12 music cues itself, uses 44 voice lines whose licence
is ⛔ **unverified since the VoxCPM2 re-identification** (was called non-commercial on the
strength of the wrong model's card),
plus 5 CC BY birches (when an account exists) and 8 CC BY Zenodo entries. **It includes not one
paid and not one unlicensed asset**, and `by-nc` / `by-nc-sa` / `by-sa` from Objaverse (11.1% of
the corpus) are **excluded permanently** — they would do to 3D art exactly what an unresolved
voice licence would do to sound: **make the project unshippable.**

The block to copy is `Research/birch_and_final_manifest_2026-09-27.md` §7.3. Each CC BY row
there has a Title, Author, source URL, licence URL, and a **mandatory `Modified:` line** that
must be filled in honestly before shipping — truncation, rescaling, retopology and retexturing
**are modification** under CC BY 4.0 §3(a). ⚠ **Not one mesh has been inspected with eyes**, so
there is currently nothing to put in those lines.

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

### 6.1 The shipped tree, measured 2026-12-08 — CC0 / own work only

`Content/` = **672 `.uasset`** (re-measured 2026-12-08 15:14: Art 482 · Audio 78 · `Audio_Lossy` 61 ·
`GN_Character` 27 · `GrandpaNight` 7 incl. Cutscenes 3 · `GN_Debug` 6 · `TempW35*` 11). Every shipped
class resolves to **ambientCG (CC0 1.0**, re-read live**)**, **Poly Haven (CC0**, re-read live**)**,
own/generated work (49 SFX, 12 MIT music cues, Blender-authored meshes, VoxCPM2 voice pending its own
row), or `antag_face_*` under owner ruling #4. A binary sweep `rg -a` across `Content/` for
`Quixel|Megascans` and all 17 third-party seller names returns **0 matches**. Verdict:
**0 Fab assets, 0 third-party-seller assets, 0 attribution obligations, 0 DO-NOT-SHIP.**

**The compliant procedure for any future insertion** (from the same receipt §3.3): record the exact
rendered **`License terms`** string (English locale), the **listing URL**, seller, asset title and
**fetch date**; record free/paid and the Epic account; for anything that is not `Standard License`,
record the specific licence — and for **CC BY**, creator, licence URL and a **"changes made"**
statement, with the credit landing in the shipped credits UI. ⚠ A **public** repo with raw Fab assets
is standalone redistribution, which the EULA forbids; repo visibility is `UNVERIFIED` and moot while
`Content/` is CC0-only.

**The provenance registry:** `E:\GNight\AUDIO_SOURCES.md` (54 324 B, created 2026-09-25 21:43) —
**51 sources: 44 YES / 4 NO / 3 REPLACE / 0 unclassified**, plus machine data
`Audio\audio_audit.json` and the scripts under `.tools\audio\`.
