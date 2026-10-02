# RETRACTION LEDGER — consolidated, 2026-10-01

> **This is a consolidation, not a new verdict.** Every entry below was retracted and corrected
> during the 2026-10-01 session; this file gathers them into the ledger's own format so they can be
> folded into [`docs/topic/known-false-claims.md`](../docs/topic/known-false-claims.md) (§47 onward)
> and cited from one place instead of eight.
>
> **`known-false-claims.md` was NOT edited.** This file is the hand-off. It follows that file's
> format exactly: **struck-through claim → verdict → evidence → what replaced it.**
>
> **Provenance — eight source documents, all 2026-10-01:**
> `Research/evidence/eyes_gate_2026-10-01.md` · `Research/evidence/park_census_2026-10-01.md` ·
> `Research/evidence/pie_all_levels_2026-10-01.md` ·
> `Research/grandpa_face_eyes_audit_2026-10-01.md` (incl. its appended correction) ·
> `Research/level_mesh_repoint_2026-10-01.md` · `Research/checkerboard_open_2026-10-01.md` ·
> `Research/checkerboard_rootcause_2026-10-01.md` · `Research/texture_32px_rootcause_2026-10-01.md` ·
> `Research/checkerboard_third_pass_2026-10-01.md`.
> ⚠ Three of these eight live in `Research\evidence\`, not `Research\`. A brief that lists only
> `Research\*.md` will miss half the retractions.
>
> **Evidence rule applied throughout:** every citation below was re-read **in this session**. File
> sizes and JSON fields were read with `Get-Item` / `ConvertFrom-Json`; log lines were counted with
> `[System.IO.File]::ReadAllLines` counting **lines** (never `.Matches.Count`, never
> `Measure-Object -Line`). Where a source document's own number did not survive re-adding, that is
> recorded as a caveat rather than repeated — see §1 and §5.
>
> **Count: 14 retractions/corrections** (§1–§14) **+ 1 method failure with 8 instances** (§M).

---

## Index

| § | Claim | Verdict | The control or observation that killed it |
|---|---|---|---|
| [1](#1-trees-in-the-park--none--refuted) | Trees in the park: None | **REFUTED** | 153 vegetation actors, **70** tree actors |
| [2](#2-birch-is-blocked-on-sketchfab-http-401--moot) | Birch blocked on Sketchfab `HTTP 401` | **MOOT** | Zero birch in `Content\`; the clump was authored in-repo on 27.09 |
| [3](#3-four-lights-have-no-lamp-geometry--stale) | 4 lights have no lamp geometry | **STALE** | 11 `SM_Park_Lamp` + 11 `PointLight` |
| [4](#4-the-park-has-no-buildingswallsfence) | The park has no buildings/walls/fence | **UNSUPPORTABLE AS WRITTEN** | A large wall-like mass is in frame |
| [5](#5-towers-walk-animation-never-plays--refuted-by-instrument) | Tower's Walk animation never plays | **REFUTED** | 73/73 gate samples `live='…_GN_Walk'` while the line count read **2** |
| [6](#6-the-materials-compile-fine-standalone--retracted) | The materials compile fine standalone | **RETRACTED** | `recompile_material` is async — the zero measured the process exit |
| [7](#7-the-failing-set-is-unstable-so-it-is-environmental--retracted) | The failing set is unstable ⇒ environmental | **RETRACTED** | Home-only run 3: 14 failures, image identical to run 2 |
| [8](#8-the-checkerboard-is-a-capture-harness-artifact--retracted) | The checkerboard is a capture-harness artifact | **RETRACTED** | Run 5 changed the statistics and not the picture |
| [9](#9-failed-to-compile-material--default-material--checkerboard--retracted) | Compile failure ⇒ default material ⇒ checkerboard | **RETRACTED** | Run 5: **zero** such warnings, grid persisted |
| [10](#10-materials-that-sample-textures-fail-to-compile--retracted) | Materials that sample textures fail to compile | **RETRACTED** | Rested entirely on §9 |
| [11](#11-antag_eye_mask_4k-is-broken-because-it-is-31-kb-against-a-124-mb-sibling--refuted) | `antag_eye_mask_4k` is broken (31 KB vs 12.4 MB) | **REFUTED** | 99.5 %-black compresses to ~31 KB; bright bbox 1352×148 px, alive to mip 9 |
| [12](#12-mpc_towerwet-has-no-parameters--refuted) | `MPC_TowerWet` has no parameters | **REFUTED** | `Wetness` scalar, default 0.75, via the engine API |
| [13](#13-the-32x32-textures-caused-the-checkerboard--real-bug-wrong-cause) | The 32×32 textures caused the checkerboard | **REAL BUG, WRONG CAUSE** | 15 textures fixed, image byte-identical |
| [14](#14-the-white-cloak-is-a-base-colour-problem--real-bug-different-cause) | The white cloak is a base-colour problem | **REAL BUG, DIFFERENT CAUSE** | ORM = `RGB(255,0,155)` → roughness 0 / metallic ~0.6, a mirror |
| [M](#-m-the-method-failure-eight-cheap-proxies-trusted-over-the-thing-they-proxied-for) | *the method itself* | **RETIRED** | 8 instances in two days |

---

## 1. "Trees in the park: None" — REFUTED

~~**`AGENTS.md` "Trees in the park \| None".**~~ → **REFUTED 2026-10-01.**

**Why it was wrong:** the entry rested on an *intended* asset list (a birch that was never
retrieved) and was never reconciled against the level. `L_ParkNight` has been carrying 70 tree
actors for weeks.

**Evidence** — `E:\GNight\_staging\park_census.json`, read this session:

| Field | Value |
|---|---|
| `actor_count` | **314** |
| `vegetation_count` | **153** |
| `by_class.StaticMeshActor` | 289 |
| `map_confirm.editor_world` / `.get_current_level_name` | `L_ParkNight` / `L_ParkNight` (two independent sources — §45's rule) |

Tree actors by mesh, re-grouped from the same JSON this session:
`SM_ParkTree_Decid 15 · SM_ParkTree_Broad 14 · SM_ParkFir 14 · SM_ParkSpruce_Trunk 7 ·
SM_ParkSpruce_Canopy 7 · PH_dead_tree_trunk 4 · SM_ParkTree_Broad2 3 · SM_ParkPine_Canopy 3 ·
SM_ParkPine_Trunk 3` = **70**.

> ⚠ **CAVEAT — the source document's own count does not survive re-adding, and must not be carried
> forward.** `park_census_2026-10-01.md:51` and `:56` say **67** trees, but the table in that same
> document (`:40-49`) sums to **70**. The delta is exactly `SM_ParkTree_Broad2` (3), i.e. 67 is the
> count with that mesh excluded. **Write 70, or write nothing.** The load-bearing figure is
> **153 vegetation actors** — that one is unambiguous.
>
> This is a correction *inside* a retraction, and it is worth recording for exactly the reason
> §M is: **a number nobody re-added is a number nobody checked.** Standing rule 18 already says a
> percentage needs its provenance; this is the same defect one row up.

**What replaces it:** "153 vegetation actors, 70 of them trees, all Poly Haven + ambientCG (both
free and redistributable)." Source: `park_census_2026-10-01.md` §"The census".

---

## 2. "Birch is blocked on Sketchfab HTTP 401" — MOOT

~~**`AGENTS.md` §2.6: "Sketchfab returns `HTTP 401` anonymously; one free account would unblock the
birches. That decision is LO's, not an agent's."** ~~
~~**The park row: "Birch closed on existence and licence, blocked on retrieval (`HTTP 401`)."~~~~

→ **MOOT 2026-10-01. The constraint was relieved, not resolved — and it never gated anything.**

**Why it was wrong:** the block was recorded against an asset the project **did not use**. The
park's trees came from Poly Haven and ambientCG, which are free without a login. The `401` was
being carried as a live decision for a week against a zero.

**Evidence, three independent kinds:**

1. **Nothing named birch exists.** `park_census.json` → `anything_named_birch` = `[]`. No asset under
   `Content\` matches "birch".
2. **A birch clump was authored in-repo, before the blocker was ever written.**
   `E:\GNight\_staging\geo\out\SM_GapBirchClump.obj`, **5 278 765 B**, mtime **27.09.2026 16:08:58**.
   Line 1, verbatim:
   `# Night with Grandpa -- gap props, authored by gen_gap_props.py`
   ⚠ It sits in `_staging\geo\out\`, **not** in `Content\` — which is why the census finds no birch
   actor, and also why "the birch does not exist" is only true *in the level*.
3. **The project's own decision record** at `park_census_2026-10-01.md:76-81`: *"This is a
   constraint RELIEVED, not a problem created… the decision that was being held back for LO does
   not need to be taken."*

**What replaces it:** the park's vegetation provenance is **Poly Haven** (`island_tree_02`,
`quiver_tree_01_02`, `fir_sapling_b/c`, `dead_tree_trunk`, `street_lamp_01`) + **ambientCG**
(`grass_bermuda_01`, `grass_medium_02`, `shrub_01..04`, `weed_plant_02`, `fern_02`) — both CC0. The
zero-purchase rule in `AGENTS.md` §2.6 is satisfied today. **What still needs doing is recording
that provenance in `README.md`** (outcome #11) — a documentation task, not a licence question.

> **The standing rule survives for any future need:** no logins without LO's say-so. Nothing in
> the park currently requires one.

---

## 3. "Four lights have no lamp geometry" — STALE

~~**`AGENTS.md` park row: "4 lights have no lamp geometry, `ParkWallLamp` floats on no wall".**~~
→ **STALE AS WRITTEN, 2026-10-01.**

**Why it was wrong:** the count of *lights without geometry* was taken from a census that did not
count lamp *actors*. The geometry existed the whole time.

**Evidence** — `park_census.json`: `lamp_count` = **11**, every one
`"mesh": "SM_Park_Lamp"`; `by_class.PointLight` = **11**.

> ⚠ **UNVERIFIED, and it must travel with the number: the pairing is not proven.** `loc` came back
> **empty (`[]`) for all 11 lamps** — `get_actor_location()` failed for every one. So this census
> proves **existence and count**, never **placement**. The honest statement is **"the geometry
> exists"**, not **"every light has its fixture."** Closing command: re-read
> `get_actor_location()` for the 11 lamp actors and compare each against its `PointLight`.
>
> This is §41's rule (`find_actors` filters on LABEL, so counts that will justify a level edit must
> come from a full census) applied to a *different* instrument with the *same* failure direction:
> a failed read is not a negative.

**What replaces it:** 11 `SM_Park_Lamp` actors and 11 `PointLight`s exist; placement unverified.

---

## 4. "The park has no buildings/walls/fence" — UNSUPPORTABLE AS WRITTEN

~~**`AGENTS.md`: "Park has no buildings/walls/fence."**~~ → **NO LONGER SUPPORTABLE AS WRITTEN,
2026-10-01. The underlying item stays OPEN.**

**Why the old wording fails:** the render gate's own `OK` verdict on `parknight_01_wide_interior`
shows **a large dark mass centre-right** and, on `parknight_04_exterior`, **a mottled grey mass
upper left** — both wall-like. *"No walls"* and *"there is a large wall-like mass in frame"* cannot
both be true, and the image is the newer evidence.

**Evidence:** `eyes_gate_2026-10-01.md:90-93`, judged from the tool's own sidecar verdicts
(14 of 16 `OK`).

> ⛔ **UNRESOLVED, deliberately not settled.** *Which* object it is — `SM_ParkWall`, a rock, a
> cliff — cannot be told from the image. **Do not record "the park has walls" either.** The item
> closes only when the mass is identified by name from a census, not from a picture.
>
> Note also what the same document says about the eyes-gate's reach: `L_ParkNight` shots 02 and 03
> are `NEAR-BLACK-CHECK-FRAME`, and `NEAR-BLACK-CHECK-FRAME` **means the tool refuses to read a dark
> frame as a dark scene.** So no verdict about the park's *ground* or *enclosure* may be taken from
> those two shots at all (`eyes_gate_2026-10-01.md:53-65`).

**What replaces it:** "the park has a substantial wall-like mass in frame; its identity is
`UNVERIFIED`." The enclosure item remains open.

---

## 5. "Tower's Walk animation never plays" — REFUTED BY INSTRUMENT

> ⛔ **This is the most instructive entry in the ledger, because the error was the *measurement*, not
> the conclusion. It also produced the cheapest correction in the project: one sampled field.**

~~**An earlier draft of `pie_all_levels_2026-10-01.md`:**
~~> Tower's Walk animation never plays, and Factory's does.~~
~~> `L_TowerNight : 1 anim play, GN_Idle only, 30 move requests`~~

→ **REFUTED 2026-10-01, by sampling the gate instead of counting a log line.**

**Why it was wrong:** `PlayAnim` is called **only when the gate flips**. `threat anim play` is a
**flip counter, not a gait measurement.** One line is fully consistent with *"walked the entire night
without a single flip"* — which is what was happening.

**Evidence** — `E:\GNight\_staging\pie_L_TowerNight_164811.log` (3 487 lines), counted this session
with `[System.IO.File]::ReadAllLines`, **counting lines**:

| Measure | Value |
|---|---:|
| `wander anim gate` samples | **73** |
| … with `live='GN_Grandpa_Anim_GN_Endo_GN_Walk'` | **73 / 73** |
| … `state=EGNThreatState::Wander` | **73 / 73** |
| … `move_idle=0` (moving) | **69** |
| … `move_idle=1` | **4** |
| **`threat anim play` lines — the proxy that was trusted** | **2** |

Last two samples, `:3447` and `:3448`, verbatim (trimmed):
`wander anim gate state=EGNThreatState::Wander move_idle=0 idle_s=0.000/1.200 moving_s=10.000/0.600
should_patrol=1 was_patrolling=1 live='GN_Grandpa_Anim_GN_Endo_GN_Walk'`
— `moving_s` runs to 13.000 against a 0.600 delay.

**Two lines read a night of continuous walking.** Factory's 25 `anim play` lines were 25 genuine
flips; Tower's 2 were 2 flips around a state that was *already* Walk when sampling began.

**What replaces it:** the gait gate is correct on Tower — 73/73 samples in the walk cycle,
`move_idle` correctly false while moving, accumulator far past threshold. **The instrument was
removed after use** so the shipped build does not emit a 2-second log line per threat; the sample
survives in the log above.

**Transferable:** a count is a proxy, and this one silently reads `2` for a night of walking.
**Record the measurement method next to the claim** — that is the only reason this was caught
(`pie_all_levels_2026-10-01.md:108-113`).

---

## 6. "The materials compile fine standalone" — RETRACTED

~~**"The same materials that 'cannot compile' in a gate run compile cleanly on the same machine,
same build, same binary"** — from `checkerboard_rootcause_2026-10-01.md` Control 1, which printed
`Failed to compile Material count: 0`.~~

→ **RETRACTED 2026-10-01. The zero measured the process exit, not the shader.**

**Why it was wrong:** `MaterialEditingLibrary.recompile_material` is **asynchronous**. The session
exited before the result flushed, so the script read `0` because the run had ended — not because
anything compiled.

**Evidence:** stated by the lane that made the claim, twice, in its own later documents —
`texture_32px_rootcause_2026-10-01.md:79-81` and `checkerboard_open_2026-10-01.md:62-64`, both
under the heading *"Two retractions of my own, and why they happened."*

**What replaces it:** nothing — the control is void. It must not be cited as evidence that the
materials are healthy *or* unhealthy.

---

## 7. "The failing set is unstable, so it is environmental" — RETRACTED

~~**`checkerboard_rootcause_2026-10-01.md` Control 2: the failing set differs between two gate runs
(14 vs 15, symmetric difference 3 materials), therefore *"an unstable failure set is the signature
of something environmental — most plausibly shader-compiler resource pressure."*~~

→ **RETRACTED 2026-10-01. The 3-material difference was over-fitted noise between two runs that
also rendered different levels.**

**Evidence:** a Home-**only** third run gave **14 failures** and an image effectively identical to
run 2 — avg RGB `207,122,33` in both, checker-orange **32.53 % vs 32.59 %**. The core 13 are stable.
`texture_32px_rootcause_2026-10-01.md:82-85`; restated `checkerboard_open_2026-10-01.md:65-69`
(*"I over-fitted a 3-material difference between two runs that also rendered different levels"*).

**And it is now moot twice over:** §9 shows the warning count is **run-dependent anyway** (14 at
default verbosity, **0** at `VeryVerbose`, on identical work).

**What replaces it:** nothing. The instability argument is withdrawn in both directions — it is
neither evidence of environment nor evidence of a defect.

---

## 8. "The checkerboard is a capture-harness artifact" — RETRACTED

> ⛔ **The whole checkerboard investigation produced a causal claim, retracted it, replaced it with a
> different causal claim, and retracted that one too. All three documents are on disk. Read the
> third; do not read the first two for a cause.**

~~**`checkerboard_rootcause_2026-10-01.md` (title and conclusion): "The checkerboard is a CAPTURE
HARNESS artifact"; "the mesh re-point was probably never the problem"; "the render simply cannot
display them because the harness cannot compile their shaders."**~~

→ **RETRACTED 2026-10-01 by run 5.**

**Why it was wrong:** it rested on §6 (void — the compile probe was async) and §7 (void — the
instability was noise). With both controls gone, the only thing left was a coincidence: the warning
appeared in the same runs as the grid.

**Evidence:** `checkerboard_third_pass_2026-10-01.md:6-31`. Run 5, Home-only, with
`-LogCmds="LogMaterial VeryVerbose,LogShaderCompilers VeryVerbose,LogShaderCompilers Verbose"`:

| | run 3 | run 4 | **run 5** |
|---|---|---|---|
| `Failed to compile Material` | 14 | 14 | **0** |
| avg RGB | (207,122,33) | (207,122,33) | **(93,35,4)** |
| checker-orange | 32.53 % | 32.50 % | **2.31 %** |
| frame verdict | — | — | **OK** |

⚠ **Read this table carefully — it is the strongest evidence in the ledger and it cuts both ways.**
Run 5's *statistics* moved enormously (2.31 % vs 32.53 % orange, frame verdict `OK`) and yet
**looking at it, it is still a regular grid of squares across every surface — walls, ceiling, floor,
one consistent density** (`checkerboard_third_pass_2026-10-01.md:17-19`).

**The decisive test has still not been run:** render Home through `render_gate_capture.py`, a
different implementation that spawns its own light. *If Home comes back textured there, it is a
harness artifact and a dozen prior verdicts need retracting. If gridded, the grid is real.*

**What replaces it — the current standing (`checkerboard_third_pass_2026-10-01.md:33-75`):** everything
is established and none of it explains the grid. ✅ materials assigned to every Home actor · ✅
graphs rich and bound (20–29 expressions) · ✅ texture resolution repaired and read back · ✅
compression clean · ✅ no `OverrideMaterials` in the `.umap` · ✅ materials compile (run 5) ·
⛔ **the image is still a regular grid.** Three candidates remain, none confirmed, and the
**leading** one is that it **may not be a defect at all**: `PaintedPlaster017` and `Planks021` are
ambientCG sets of *tiled architectural surfaces*, so a UV scale that repeats the tile many times
reads as a grid.

> **Note the shape of the survivor:** "everything is correct and it still looks like a placeholder"
> is a claim about UV scale, not about materials. Do not let the next lane re-open the material
> graphs on this evidence.

---

## 9. "Failed to compile Material ⇒ default material ⇒ checkerboard" — RETRACTED

~~**`checkerboard_rootcause_2026-10-01.md` (title and §"What the log says"): the log says
unambiguously `LogMaterial: Warning: …\M_Home_Walls.uasset: Failed to compile Material for platform
PCD3D_SM6, Default Material will be used in game` — 15 materials report it — and "Default Material"
*is* the checkerboard. That is the mechanism, stated by the engine."~~

→ **RETRACTED as a defect claim 2026-10-01. It was a coincident warning, not a mechanism.**

**Why it was wrong:** the engine's sentence is *"this happened"*; it is not *"this is why."* The
causal step from a warning to a cause was never tested — and when it was tested, the warning
vanished and the picture did not.

**Evidence:** run 5, above — **`Failed to compile Material` count = 0**, and the grid is still there
(`checkerboard_third_pass_2026-10-01.md:10-31`).

**And the warning itself is now suspect, in a way worth its own standing note:**

> ⛔ **14 failures at default verbosity, 0 at `VeryVerbose`, on identical work. That is not a
> property of the materials. It is a property of the run.** The leading reading is shader-compile
> load or cache timing — verbose logging slows the process, which gives the async compiler time to
> finish (`checkerboard_third_pass_2026-10-01.md:25-29`).
>
> **So a `Failed to compile Material` line count is a measurement of the logging configuration.**
> Combined with §6 — a *direct* compile probe reading 0 because the call is async — **the project
> currently has no instrument for this question at all.**

**What replaces it:** keep the warning as an observation about one configuration. To get a cause,
one run at `LogMaterial VeryVerbose` **on a level that actually uses one of the failing
materials** — the earlier verbose attempt produced no error text because it ran in a park session
where none of them are in scope, so nothing was ever compiled
(`checkerboard_open_2026-10-01.md:76-88`).

---

## 10. "Materials that sample textures fail to compile" — RETRACTED

~~**The discriminator that survived three runs:** *every material that samples a texture fails;
every material that samples none compiles.* Supporting rows: `M_Park_Bark` 0 collection nodes /
8 expressions / no texture samples → compiles; `M_Concrete002_Ground` 6 expressions, 4 `TextureSample`
+ 2 `TextureCoordinate` → fails. (`texture_32px_rootcause_2026-10-01.md:38-46`;
`checkerboard_open_2026-10-01.md:24-43`.)~~

→ **RETRACTED 2026-10-01. It was built on the compile failures, and §9 shows those are
run-dependent.**

**Evidence, verbatim** (`checkerboard_third_pass_2026-10-01.md:47-50`):

> *"The discriminator that seemed strongest — materials that sample textures fail, ones that sample
> none compile — was built on the compile failures, and the compile failures have just been shown to
> be run-dependent. **That discriminator is retracted too.**"*

> **Worth keeping:** the *underlying* observation is real and reproducible — procedural materials do
> render, textured ones do not (`M_Park_Bark` renders with real surface detail; the Home interiors
> do not). What is withdrawn is the **compile-failure mechanism** offered for it. Textured-vs-
> procedural remains a live discriminator of the **grid**; it is no longer evidence about the
> **compiler**.

---

## 11. "`antag_eye_mask_4k` is broken because it is 31 KB against a 12.4 MB sibling" — REFUTED

~~**`grandpa_face_eyes_audit_2026-10-01.md` §0 row 2 and §1.4, the report's headline eye finding:
`antag_eye_mask_4k.uasset` is **31 375 B** against its sibling `antag_face_4k.uasset` at
**12 448 667 B** — *"A 4096×4096 BC1 mip chain is ~12.4 MB… The mask is 397× too small to hold its
own mip chain, so it resolved at roughly 128²–256². The eye band is ~3.4 % of UV height; at that
resolution the two ovals are 4–9 texels tall, which mip-collapses to zero at gameplay distance."*
Conclusion and R2 both followed: *"the import lost the resolution"*, *"the fix is a re-import."*~~

→ **REFUTED the same day, by the report's own appended correction
(`grandpa_face_eyes_audit_2026-10-01.md:473-517`, orchestrator). The peer was wrong.**

**Why it was wrong:** a **size comparison against the wrong peer.** `antag_face_4k` is a
**detailed face texture** — it is *expected* to compress badly. A **99.5 %-pure-black mask** is the
cheapest data there is. Comparing the two says nothing about whether the import worked.

**Evidence, measured on the source image:**

| | Value | How |
|---|---|---|
| `Art\WIP\antag_eye_mask_4k.png` | **101 480 B**, **4320 × 4320** | re-read this session (`Get-Item` + `System.Drawing.Image.FromFile`) |
| bright bounding box | **x 1300..2651, y 2180..2327 = 1352 × 148 px** | `grandpa_face_eyes_audit_2026-10-01.md:494-496` |
| fraction of image | 31.3 % of width, 3.4 % of height | same |
| eyeball width at mip 9 (8×8) | **2.6 px — still readable** | mip table `:502-508` |
| at mip 11 (2×2) | 0.66 px — sub-pixel | same |
| **re-import result** | **31 488 B — essentially unchanged** | `:510-512` |

**A wide horizontal band — both eyes together — that survives minification to mip 9.** And a
re-import of a near-black image *should* come back at ~31 KB. **The 31 KB is evidence the import was
fine, not evidence against it.** Both halves of the original diagnosis are therefore retracted: the
file size is expected, and the ovals do not collapse.

> ⚠ **The size-gate heuristic survives, inverted.** R2 said *"the re-imported asset must land in the
> megabytes — that byte count is the acceptance test."* **That acceptance test would have failed a
> correct fix.** Do not use file size as an acceptance gate for a near-black texture.

**What replaces it — and the open question it hands back:** the eyes remain unproven on screen, but
the next step is **not** a re-import. It is to find out whether `GN_Face`'s emissive chain actually
evaluates at runtime, which no artefact on disk currently answers
(`grandpa_face_eyes_audit_2026-10-01.md:518-536`).

**Unaffected by this correction** (they stand): the "pixel-verified glowing eyes" claim is still
unsupported by anything openable — the cited artefact is a **failed Blender render with an
area-light gizmo** and a ray-tracing error string burned across the head; the flicker series is not
on disk; `eyes_gate_retry.json` reports `bytes_b64: 0` in all 11 captures with its own verdict
`"MATERIAL DID NOT TAKE"`. And nothing in C++ writes `EyeEmissive` — 0 `SetScalarParameterValue`
hits across 67 files / 65 142 lines, with working positive controls in the same pass, which by
design is fine *if* the `MaterialExpressionTime` chain is genuinely self-animating.

---

## 12. "`MPC_TowerWet` has no parameters" — REFUTED

~~**A substring scan over `MPC_TowerWet.uasset` found no parameter names, so the collection was
reported as empty — which made the `CollectionParameter` type mismatch the leading smoking gun for
the checkerboard.**~~ → **REFUTED 2026-10-01. It defines `Wetness`.**

**Why it was wrong:** **a negative from a byte scan.** `MPC_TowerWet.uasset` is **1 986 B**. A
1 986-byte package is the most compressible thing in `Content\`, and a parameter name that lands in
a name table that this scan missed reads as absent.

**Evidence, via the engine this time** — `E:\GNight\_staging\mpc_report.json`, re-read this session:

```
:147-152   "scalar_parameters": [ { "default": 0.75, "name": "Wetness" } ]
:154-156   "requested": { "Wetness": 10 }
:3-7       control  /Game/Art/AC_Concrete002/M_Concrete002_Ground -> collection_parameters: []
:108-111   /Game/Art/Park/M_Park_Bark                               -> collection_parameters: [], 8 expressions
```

Ten materials ask that collection for `Wetness`. It answers. **The scan that said otherwise was
wrong — the fourth time in this session a substring search over a binary reported an absence that
was not there** (`checkerboard_rootcause_2026-10-01.md:84-86`).

> ⚠ **`WetTint` is asserted but NOT confirmed by the artefact on disk.**
> `checkerboard_open_2026-10-01.md:48-49` says the collection defines `Wetness` (scalar) **and
> `WetTint` (vector)**. `mpc_report.json` dumped only `scalar_parameters` — there is no
> `vector_parameters` key, so the report **does not show `WetTint`.** A byte scan this session
> returns `WetTint` = present, with `Wetness` = present as a working positive control — but **that
> is the very instrument §M is about**, and a *presence* from a byte scan is weak evidence where an
> *absence* is worthless.
> **`WetTint` is `UNVERIFIED`.** Closing command: call
> `get_vector_parameter_names()` / `get_vector_parameter_default_value()` on
> `MPC_TowerWet` — both are already exposed (the members are listed at `mpc_report.json:132-133`),
> the report simply never called them.

**And the hypothesis is dead twice over.** Even with `Wetness` present, the MPC type-mismatch story
cannot be the cause: **`M_Concrete002_Ground` — the control — has ZERO collection parameters and
still fails**, confirmed in both reports (`mpc_report.json:3-7`;
`matgraph_report.json` → the control has 6 expressions, `TextureCoordinate 2` + `TextureSample 4`,
no `MaterialExpressionCollectionParameter`).

**What replaces it:** `MPC_TowerWet` defines `Wetness` (scalar, default 0.75); `WetTint` unverified.
The MPC hypothesis is closed.

---

## 13. "The 32×32 textures caused the checkerboard" — REAL BUG, WRONG CAUSE

~~**`texture_32px_rootcause_2026-10-01.md` (title): "The art was fine, the meshes were fine, the
capture harness was fine. **The textures were 32 pixels wide.**"** ~~
~~`checkerboard_rootcause_2026-10-01.md` also superseded, declaring *"The mesh re-point was probably
never the problem."*~~

→ **The 32×32 textures are a REAL bug and are FIXED. They are NOT the cause of the checkerboard.**

**Why the causal claim failed:** a 32×32 albedo+normal+roughness triple tiled across a wall **is** a
regular repeating grid — which is why it looked exactly like UE's default-material checkerboard and
sent two rounds of diagnosis after the material graphs. The diagnosis was right about the symptom
and wrong about the cause, because the fix was then tested and the picture did not move.

**Evidence — the fix was applied and the image did not change**
(`checkerboard_open_2026-10-01.md:7-20`):

| | before fix | after fix |
|---|---|---|
| avg RGB | (207,122,33) | **(207,122,33)** |
| checker-orange | 32.53 % | **32.50 %** |
| distinct colours | 115 | **114** |

**Byte-for-byte the same image.**

**The bug itself, which is real and worth keeping:**

| Set | was | source on disk | used by |
|---|---|---|---|
| `PaintedPlaster017` | **32×32** | 1024×512 | `M_Home_Walls`, `M_Home_Ceiling` |
| `CorrugatedSteel009` | **32×32** | 1024×512 | `M_Home_Roof` |
| `Bricks097` | **32×32** | 1024×512 | — |
| `Asphalt033` | **32×32** | 1024×1024 | — |

Six sibling sets imported correctly at 1024×1024 (`Planks021`, `Plaster007`, `Rust004`,
`Concrete002`, `MetalPlates006`), so this was a **per-set import failure, not a project setting.**

**Fix:** `replace_existing_settings=True`. `AssetImportTask` has **no `max_texture_size` property in
5.8.3** (probed, 37 members; the only size-adjacent one is `options`) — assuming the property cost a
run. **The 32 px cap lived in each asset's stored import data**, so re-importing while *preserving*
that data faithfully reproduced the bug — which is exactly what the first attempt did with
`replace_existing_settings=False`. Result: `SUMMARY textures grown: 15  sets with problems: 0`, every
size read back through `blueprint_get_size_x/y`, not assumed.

> **The last line of that document is the transferable one** (`texture_32px_rootcause_2026-10-01.md:106-110`):
> *"`blueprint_get_size_x()` found in one probe what no amount of reading `.uasset` bytes could."*
> **A stored import setting is invisible to any grep.**

**What replaces it:** the textures are repaired and correct; **once the grid's cause is found they
are what actually reaches the screen.** They are not the grid's cause.

---

## 14. "The white cloak is a base-colour problem" — REAL BUG, DIFFERENT CAUSE

~~**The white hood / pale cloak is caused by the base-colour texture** — i.e. the albedo reaching
the shader is white, and the fix is to re-tint it.~~ → **REFUTED 2026-10-01. Real bug, and the base
colour is innocent.**

**Why the wrong cause was plausible:** `_staging/shots/grandpa_tinttest.png` (29.09 06:58) shows
**black in Unlit** and **white in Lit**, which reads like "the albedo is white and lighting is
wrong." It is the opposite, and the pair is the proof.

**Evidence — `T_GNCloth_ORM.png`, re-measured this session (`System.Drawing`, 2048×2048, 64 px
stride):**

| File | dominant sampled RGB | decode (R=AO, G=Roughness, B=Metallic) |
|---|---|---|
| `_staging\tex\T_GNCloth_ORM.png` (2 684 940 B) | **`255, 0, 155`** | AO 1.00 · **Roughness 0.00** · **Metallic ≈ 0.6** |
| `_staging\tex\T_GNCloth_ORM_FIXED.png` (3 357 970 B) | **`255, 217, 0`** | AO 1.00 · Roughness 0.85 · Metallic 0.00 |

**100 % of the hood and cloak were authored as a zero-roughness, near-metallic mirror.** A
roughness-0 surface under any strong environment light returns the environment almost undiffused —
**so a genuinely near-black cloak renders white.**

**The decisive test, and it is why the albedo is innocent:** Unlit shows albedo only, and it reads a
solid **BLACK silhouette**. The albedo reaching the shader is dark. The whiteness is produced
**entirely by the lighting response** — the specular lobe.

**The base colour is confirmed correct by three independent checks:**
`T_GNCloth_BaseColor.jpg` (near-black woven fabric, ~0.02–0.03) · `T_GNCloth_BC2.jpg` (same) ·
`_staging/shots/grandpa_clothfix.png` (the Content-Browser thumbnail for the selected
`T_GNCloth_BaseColor_Dark` is near-black). **Do not re-tint the base colour.**

**Status: FIXED and PROVEN — with a positive control rather than by the asset merely growing:**

```
control, OLD placeholder source -> 3 004 549 B
control, NEW corrected  source  -> 3 409 991 B
live asset after re-import      -> 3 410 114 B   (123 B delta = longer name string)
VERDICT PASS, +405 442 B
```

Live asset re-read this session: `Content\GN_Character\T_GNCloth_ORM.uasset` = **3 410 114 B**,
mtime **01.10.2026 20:36:37** — matches the correction exactly. Both scratch control assets were
deleted; `Content\GN_Character` holds zero `T_GNCloth_ORM_CONTROL*` leftovers. No `.umap` was opened
or saved.

> **Why the control was necessary:** *"The exported readback PNG used in the first attempt produced
> **no file and no error**, so it was discarded rather than reported from — which is why the control
> exists."* An export that silently produced nothing would have been reported as "the fix did not
> take." **This is §6 in a different costume: an async/silent operation read as a negative.**

**What replaces it:** `T_GNCloth_ORM` was an unauthored flat-magenta placeholder. Fixed to
AO 1.00 / roughness 0.85 / metallic 0.00 with ±0.035 roughness variation so it is not one dead-flat
specular lobe, re-imported, and proven by control. **The base colour is correct and was never the
cause.** (One residual `UNVERIFIED`: whether `GN_Cloth`'s `BaseColor` **pin** is actually wired to
the `T_GNCloth_BaseColor_Dark` sample — one `ComponentMask` cannot drive four pins, so the graph is
demonstrably under-built. R1 stands either way.)

---

## M. THE METHOD FAILURE — eight cheap proxies trusted over the thing they proxied for

> **This is the most valuable part of the day's output, and it is a single class of error, not eight
> unrelated mistakes.** Each proxy was a *reasonable measurement of something*. Each pointed at a
> cause that a **direct look** contradicted. The count climbed **four → five → six → eight** across
> the day as each correction added an instance
> (`checkerboard_rootcause_2026-10-01.md:124-129` → `texture_32px_rootcause_2026-10-01.md:100-110`
> → `checkerboard_third_pass_2026-10-01.md:78-82`).

| # | The proxy | What it reported | What was actually true | Ledger entry |
|---|---|---|---|---|
| 1 | **byte scan** for the `_MAX` UENUM sentinel over a `.uasset` | absent | present | — (earlier session) |
| 2 | **name-table read** of the cutscene camera-cut track | `bindings=1`, camera cut bound | **no camera-cut track at all** — the package's NAME TABLE keeps every name ever referenced | `known-false-claims.md` §34 |
| 3 | **byte scan** for `MPC_TowerWet`'s `Wetness` | no parameters | `Wetness` scalar, 0.75 | **§12** |
| 4 | `anim play` **line count** | Tower never walks (`1 anim play`) | 73/73 gate samples in `GN_Walk` | **§5** |
| 5 | **brightness histogram** on a single frame | sky 86.7–89 % pure black; factory ~95 % black | unadapted auto-exposure — a measurement artifact | `known-false-claims.md` §3 |
| 6 | **`recompile_material` return value** | materials compile fine (`count: 0`) | async call — the zero measured the **process exit** | **§6** |
| 7 | **`Failed to compile Material` log-line count** | 14–15 broken materials ⇒ default material ⇒ checkerboard | 0 at `VeryVerbose`; run-dependent, not a property of the materials | **§9** |
| 8 | **fabricated control texture path** | a Park texture at a path that does not exist | *(the path is named at `texture_32px_rootcause_2026-10-01.md:104` but **not** re-derivable from the documents at hand — `UNVERIFIED`)* | §M |
| 9 | *(related)* **fabricated export/readback** | fix did not take | PNG export produced **no file and no error**; discarded rather than reported | **§14** |
| 10 | *(related)* **stored import setting** | — | a 32 px cap invisible to any grep; only `blueprint_get_size_x()` found it | **§13** |

**Two of the ten produced a confident wrong verdict that survived a commit** — instances 2 and 3.

### The rule that came out of it

> ## **A summary line is not a mechanism. And a negative from a binary scan needs a positive control.**

Both halves are load-bearing and they are separate failures:

- **A summary line is not a mechanism.** `Failed to compile Material, Default Material will be used`
  is a report *that something happened*, not a statement of why — and in this case the report itself
  turned out to be configuration-dependent. Same shape as `threat anim play` (a flip counter read
  as a gait), `find_actors` (a label filter read as a census), and `expectedState=Charge` (a logged
  expectation read as a command — standing rule 26).
- **A negative from a binary scan needs a positive control.** In every case here the reliable
  instrument was **asking the engine through `unreal` and reading the value back**, and **asking it
  twice.** Absence of a string in a 1 986-byte package is not evidence of absence in the asset.

### The three standing rules this earns

Fold these into `known-false-claims.md` as rules **31–33**, after the existing 30:

> **31. A summary line is not a mechanism.** A count, a log line, a return value, a filename or a
> returned object is a **measurement of a proxy**. Before writing a cause, name **what the proxy
> stands for** and check that the proxy and the thing cannot come apart. If they can — a flip
> counter for a gait, a warning for a mechanism, a label filter for a census — the proxy is not
> evidence. **§5, §9.**
>
> **32. A negative from a binary scan needs a positive control, in the same pass, from the same
> instrument.** Absence of a string in a `.uasset` is not evidence of absence in the asset — §11
> (size against the wrong peer), §12 (a 1 986-byte MPC), §13 (a stored import setting), and the
> camera-cut track. **Prove the instrument on something you already know, then read the value back
> through the engine.** Standing rules 23 and 24 are the same discipline for the editor toolsets.
>
> **33. Compare against the right peer.** A size, a count or a ratio is meaningless without knowing
> what it is being compared *to*. §11 compared a near-black mask against a detailed face texture and
> concluded the mask was broken; both numbers were correct and the comparison was meaningless.
> **State what the peer is and why it is the right peer.**

### And the pattern underneath all ten

Every instance was an **absence read as a fact**, produced by a cheap instrument, under schedule
pressure, pointing at a defect that **failed to change** when it was fixed. Two of them (§13's
32 px textures, §14's cloth ORM) were **real bugs found by a wrong method** — the diagnosis was wrong
and the work was still right. **A wrong mechanism does not make the finding wrong, and it does not
make the finding right either.** Record them apart.

---

## U. Open items carried out of this ledger — do not mistake these for retractions

These are holes in the register, not corrections. Each needs a closing command.

| # | `UNVERIFIED` | Closing command |
|---|---|---|
| U-1 | **`L_TowerNight` and `L_HomeDawn` have no PIE run.** `pie_all_levels_2026-10-01.md` is the receipt for all four, but the two Tower logs are the fragile ones — `pie_L_TowerNight.log` is a 200 s diagnostic that **overwrote** the 360 s full-night receipt before the clobbering bug was fixed, and the earlier 360 s win **no longer exists on disk**. Its outcome is reported from a transcript, not a file. | Re-run Tower's full night; `run_level_pie.ps1` now stamps `pie_<Map>_<HHmmss>.log` and refuses to clobber, so a re-run is cheap and durable. |
| U-2 | **Factory's pawn position.** `AGENTS.md` records the Factory `PlayerStart` at `(2100,-2100,200)`; the live run puts the pawn at `(5600,-5600,89)`. The pawn **did** spawn (no `Couldn't spawn Pawn`, no `FindPlayerStart`) — so this is a position question, not a spawn failure. | Re-measure the authored position from the level. **Do not trust the table.** Same species as the Home issue already on record. |
| U-3 | **Lamp↔light pairing.** `get_actor_location()` returned `[]` for all 11 lamps (§3). | Re-read locations; compare each lamp against its `PointLight`. |
| U-4 | **`WetTint` on `MPC_TowerWet`.** Asserted, not shown by the report that dumped only scalars (§12). | `get_vector_parameter_names()` — already exposed, just never called. |
| U-5 | **The checkerboard itself.** Not closed. Three candidates, none confirmed; leading one is UV scale, and it **may not be a defect at all** (§8). | Render Home through `render_gate_capture.py` — a different code path that spawns its own light. This has been "the obvious next test" for several runs. |
| U-6 | **The park's ground material and enclosure.** Exactly the two shots the eyes gate refused to certify (`NEAR-BLACK-CHECK-FRAME`) — which means the tool declines to read them either way (§4). | The named decisive test: swap the ground slot to `M_MetalPlates006` and re-render the same camera. Still not run. |
| U-7 | **`EyeEmissive`'s actual default in the current `GN_Face.uasset`.** `eyes_rootcause_2026-09-28.md:440` cites `64.0` at offset 18317 — **not reproducible** in the current 19 824 B file (0 float32, 0 float64); the documented authored value 8.0 **is** present as float32. The material was rebuilt 26.09, after that note. | Read it in the material editor. Treat 8.0 as documented intent, not a measurement. |

---

## §F — Folding-in map

For whoever merges this into `known-false-claims.md`:

| This ledger | Goes into the main ledger as | Cross-references to add |
|---|---|---|
| §1–§4 | one combined entry, **"Park asset claims: four, all wrong"** (they share one census receipt) | §9's greybox verdict, §41 |
| §5 | its own entry — it is the instrument lesson in concrete form | new rule **31** |
| §6–§7 | one entry, **"Two controls retracted as void"** | §41 |
| §8, §9, §10, §13 | one entry, **"The checkerboard: four causal claims, four retractions, still open"** — with the run 3/4/5 table as the single receipt | §8, §21 |
| §11 | its own entry | new rule **33** |
| §12 | its own entry | new rule **32** |
| §14 | its own entry — **the only one that is FIXED and PROVEN** | §37 |
| §M | the day's headline entry, plus standing rules **31–33** | §23, §24 |
| §U | a new `UNVERIFIED` register section | `BUILD_REPORT.md` §0.13.9 |

⚠ **Three of the eight source documents are in `Research\evidence\`, not `Research\`.** If the fold-in
brief lists only `Research\*.md`, half of this ledger is invisible to it.

⚠ **Two numbers in this file were re-measured rather than inherited**, and one of them changed:
§1's tree count is **70**, not the source document's 67 (§1 caveat); §5's proxy read is **2**, not
the source document's 1. Both are recorded with the arithmetic that produced them.