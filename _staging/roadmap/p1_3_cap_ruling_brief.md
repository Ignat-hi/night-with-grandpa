# P1-3 — CS_FINALE cap/hood ruling: decision brief

**Date:** 2026-12-07 · **HEAD:** `b0cb55e` · **Lane:** read-only decision support.
This file is the lane's only write. No editor, no build, no commit, no project edit.
Every pointer below was re-read this session unless marked *inherited*.

> ## ⚖ RULED 2026-12-08: HOOD
> The owner ruled **HOOD** — Option HOOD (§3.2), the prior ruling's Option A (`_staging/roadmap/owner_rulings_2026-12-08.md` #2): push the existing hood back with a one-clip head-tilt animation, gated by **one PIE render at the `CS_FINALE` station**; **LIGHT is the recorded fallback**; **RIG only if HOOD's render fails** and a hood-off beat is still wanted. **CAP not chosen** (contradicts §8 «единственная "одежда"», most expensive). Applied: `GDD.md:79`/`:208`/`:227` amended to «откидывает капюшон»; `Research/CUTSCENE_SPECS.md` §7.1 and shot 3 marked unblocked; `docs/topic/horror-mechanics.md` CS_FINALE row updated and the CS_MIDPOINT mis-attribution fixed. Receipt: `_staging/roadmap/w17_gdd_receipt.md`. The analysis below is kept as written.

**The owner's question, in one sentence (also §8):**
*Which headwear beat ships in CS_FINALE — the GDD-literal cap as a new prop, the existing
hood pushed back by an animation, or no headwear beat at all (lighting only, GDD amended)?*

---

## 0. Premise check — the "no hood geometry" constraint is stale, and the correction changes the options

The brief this lane was given states: *"the authored Chaos Cloth asset
`Content/GN_Character/CA_GN_Cloak.uasset` is a CLOAK ONLY — there is no hood geometry."*
**Half of that is true, and the false half is the half that decides the options.**

| Claim | Verdict | Evidence |
|---|---|---|
| The **cloth asset** simulates a cape only | ✅ **TRUE** | Its sheet is **5,198 verts / 9,258 tris, z 12.728–144.002 cm** (`w299_cloak_budget_2026-11-22.md:36-41`); the pin mask steps at z 129.51→130.00 and the hood is **excluded by design** (`w167_grandpa_cape_2026-11-10.md:49-51`: *"the hood is excluded … `GNClothAssetTests.cpp` bans `head`/`jaw` permanently, so the hood was never in the proxy"*). |
| There is **no hood geometry** on the character | ⛔ **FALSE at HEAD** | The hood is part of `GN_Grandpa_v43`'s `GN_Cloth` material slot: **32,449 faces, z 12.73–181.87 cm**, described by the v4 import receipt as *"the garment, **hood included**"* (`w299_cloak_budget_2026-11-22.md:24-28`); its bottom edge is at **z 147.4** against the cape rim at z 144.0 (`w167_grandpa_cape_2026-11-10.md:182`); and the shipped frame shows a pointed black hood over the face (`Research/evidence/w300_ship_front_196cm.png`, viewed this session). |
| A **hood asset** exists under `Content/` | ❌ No separate asset — the hood has no name and no file; it is geometry inside the joined mesh | Searches in §2.5: 0 of 669 `.uasset` contain the string `Hood`; 0 files are named hood/капюшон/кепка. |

**Where the stale sentence lives, and why it survived.** `AGENTS.md:712` (Chaos Cloth row):
*"And the authored geometry is a CLOAK only — there is no hood geometry — so outcome #9's
'hood/cloak' is half-delivered at most."* That sentence entered on **2026-10-05**, before the
**v4 garment import** (`b7f214f`, **2026-11-22**) — a commit that changed the FBX
(2,281,500 → 2,393,500 B) **and** `GN_Grandpa_v43.uasset` (7,653,406 → 8,136,263 B) with a
garment the same receipt calls *"hood included"*. Nobody retracted the sentence. It has since
been copied into the newest status docs — `_staging/roadmap/docs_4_spec.md:15` and `:55`
("hood absent"), the latter citing `w167:179-188`, whose actual text at `:182` names the
**hood's bottom edge z 147.4** — and the 2026-10-01 README snapshot (`README.md:943`,
inside the block `README.md:928-934` already marks as a historical snapshot).
**The premise of this brief came from those three survivals, not from the asset.**

What is genuinely absent is a **hood bone**, and a **hood in the simulation** — not the hood.
`Research/ARCHITECTURE.md:588-590` (inherited): *"the hood has **no bone** and is **not a
separate object in UE**, so any hood-specific motion needs a new bone, which needs a re-export."*
That is still true, and it is priced in Option RIG (§3.3).

---

## 1. What the GDD specifies, quoted at current line numbers

**Five GDD passages, and the GDD's own precedence rule. Three delete the cap; two build the
finale on it** — the count is `CAP_HOOD_RULING.md:13`'s, and it still holds.

| Passage | Current line | Text (verbatim, RU; EN as in the doc where present) | Status |
|---|---|---|---|
| §1 Phase 3 | `GDD.md:79` | «Дед останавливается на пороге, **снимает кепку**, и на секунду это снова просто старик, который шёл проверять карусели. Он уходит в дождь.» / *"takes off the cap … for a second it is just an old man again"* | oldest layer; predates §8; its *phase* is superseded (§10 is the finale level) |
| §3 header | `GDD.md:103` | «Там, где §3 и §8 противоречат друг другу, **побеждает §8**.» / *"Where §3 and §8 contradict each other, **§8 wins**"* | the precedence rule, stated by the GDD itself |
| §3 | `GDD.md:111` | «**Не сохранилось:** ватник, **кепка**, 190 см.» / *"Did not survive: the jacket, **the cap**, 190 cm"* | superseded by §8 by §3's own rule |
| §8 (final design) | `GDD.md:197` | «Теперь он **эндоскелет в капюшоне** … **чёрный плащ-капюшон** (оставшийся от ватника — **единственная «одежда»**) … **Контраст «знакомое лицо на НЕ-теле» — весь хоррор образа.**» | **FINAL**; a hood, not a cap; "the only clothing" is a closed statement |
| §10 (finale level) | `GDD.md:208` | «Финал: 6:00, **Дед снимает кепку у подъезда** (эндоскелет на секунду снова «просто старик»), уходит в дождь. Титры.» | written after §8; the cap sentence copied forward from §1 |
| §11 (cutscene) | `GDD.md:227` | «**CS_FINALE (~90с):** дождь стихает → **Дед у подъезда снимает кепку** → уходит в парк → карусель останавливается → Игнат в окне → рассвет → титры.» | the scene instruction; the cap is the only headwear named |

Also in the character bible: `AGENTS.md:87` — *"a Stitchwraith-style thin metal endoskeleton in
a **black hood**, with his own grandfather's face"*.

**The conflict in one line:** §8 makes a hood the only garment and deletes the cap; §10 and §11
still stage "takes off the cap"; the GDD's own rule says §8 wins, but a win by deletion leaves
the finale without its physical gesture.

### 1.1 Other documents that specify or gate it

| Document | Lines | What it says |
|---|---|---|
| `Research/CUTSCENE_SPECS.md` | `:326-332` | **"§7.1 ⚠ Shot 3 is BLOCKED"**; recommends building shots 1, 2, 4–8 now and leaving shot 3 (8 s of 90) as a marked hole |
| `Research/CUTSCENE_SPECS.md` | `:340` | Shot 3 itself: *"Locked off. Nothing in frame moves but him. Close. His head and shoulders, **hooded**, lit from the side"* — and *"⚠ THE HEADWEAR BEAT. The cap that does not exist."* |
| `Research/CUTSCENE_SPECS.md` | `:354`, `:448` | The ruling is the only blocker on shot 3; everything else is independent |
| `docs/topic/horror-mechanics.md` | `:152` | CS_FINALE row: *"shot 3 awaits the cap/hood ruling"* |
| `docs/topic/horror-mechanics.md` | `:151` | ⚠ The **CS_MIDPOINT** row carries the same "blocked on a cap" text — **mis-attributed**: `GDD.md:226` gives CS_MIDPOINT no headwear beat. Harmless, but fix it when the ruling lands |
| `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md` | `:463-475` | §3.1's own A/B/C options and its recommendation of "the hood falls back" |
| `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md` | `:689`, `:844`, `:913`, `:979` | `CS_FINALE.1` is *"the blocking beat, currently TBD"*; `SEQ_CS_FINALE` is gated on the ruling |
| `docs/ROADMAP.md` | `:233` | P1-3 row: *"finale builds on taking the cap off; the cap was deleted in §8 … **Owner ruling** on cap/hood"* |
| `docs/ROADMAP.md` | `:274`, `:277-278` | W11-A4 *"CS_FINALE after the cap ruling"*; P1-3 is parked as an owner decision |
| `Research/BUILD_ORDER.md` | `:314-320` | **T4.1 precedes T2.4 and `SEQ_CS_FINALE`**; a hood bone would re-open the cloth paint |
| `Research/UI_SPEC.md` | — | **No headwear reference** (grep: `hood|капюш|кепк|headwear|cap` hits only a font line-cap at `:82`). UI has no dependency on this ruling |
| `Research/CAP_HOOD_RULING.md` | whole | The prior 30 KB analysis (2026-09-25) and its five options. ⚠ **Its GDD pointers are pre-rewrite**: `:29/:53/:61/:145/:156/:162` now read `:79/:103/:111/:197/:208/:227` |

---

## 2. What exists at HEAD — inventory

### 2.1 Assets (measured on disk 2026-12-07)

| Asset | Size | State | What it is |
|---|---|---|---|
| `Content/GN_Character/CA_GN_Cloak.uasset` | **1,406,888 B** (working tree, mtime 11:52:33, sha256 `d4dfdbc7…`), HEAD blob **1,401,344 B** pre-E1 | modified (E1 repair, uncommitted) | The **cloth simulation** asset. Byte scan: `ChaosClothAsset` ×5, `SkeletalMesh` ×2, `PhysicsAsset` ×5, `GN_Hood` ×0, `Hood` ×0. |
| `Content/GN_Character/GN_Grandpa_v43.uasset` | **8,135,357 B** | clean (git) | The rendered skeletal mesh. Byte scan: `GN_Face`/`GN_Metal`/`GN_Cloth` ×6 each, `CA_GN_Cloak` ×5, `SkeletalMesh` ×36, `ChaosClothAsset` ×3, `Hood` ×0. |
| `Content/GN_Character/GN_Grandpa_v43_probeA.uasset` | 7,547,042 B | clean | A probe copy; not the shipped path (`GNThreat.cpp` hard-codes `GN_Grandpa_v43`). |
| `Content/GN_Character/GN_Grandpa.uasset` | 77,400,998 B | clean | The old merged mesh; not the active one. |

**E1 cloth gates (current):** `kinematic=1482 tethers=3716 untethered_dynamic=0 bad_anchor=0
max_tether_cm=124.668 hem=7.2`, `MaxDistance enabled=1` (`_staging/roadmap/e1_cloth_receipt.md:14-18`);
suite **270 found / 269 Success / 1 Fail**, MISSING 0, the only red the red-on-purpose
chase-geometry test (`:70-79`).

### 2.2 What "the cloth asset is cloak-only" actually means

`CA_GN_Cloak` drives the **cape/skirt sheet only**:

- sim/render sheet: **5,198 verts / 9,258 tris**, bounds `x −54.7131..53.7990`,
  `y −35.3557..28.3854`, `z 12.7282..144.0021` cm (`w299_cloak_budget_2026-11-22.md:120-133`);
- the pin mask is a step at **z 129.51 → 130.00**, and `GNClothAssetTests.cpp` **bans
  `head`/`jaw` influences** in the sim sheet — *"so the hood was never in the proxy either"*
  (`w167_grandpa_cape_2026-11-10.md:49-51`);
- the hood band starts at **z 147.4**, above the cape's top rim at **z 144.0**
  (`w167_grandpa_cape_2026-11-10.md:182`) — i.e. the sim sheet ends **3.4 cm below** the hood.

So the hood is **rigidly skinned, not simulated**. That is a design contract, not an omission:
it keeps the head clear of cloth-solver cost and of the `head`/`jaw` ban.

### 2.3 The hood exists — geometry and skin weights (measured this session)

**Geometry, from the v4 import census** (`_staging/w299_mats.json`; `w299…:24-28`):

| Slot | Faces | z range (cm) | What |
|---|---|---|---|
| `GN_Cloth` | **32,449** | **12.73 – 181.87** | the garment — **hood included** |
| `GN_Metal` | 7,760 | 0.00 – 174.55 | the endoskeleton |
| `GN_Face` | 957 | 151.45 – 173.82 | the face plate |

The pre-v4 outcome audit already measured the hood as its own shell: **12,744 faces / 6,372
verts / 0 boundary edges**, sharing no vertices with the cloak (`README.md:876`;
`_staging/roadmap/docs_1_outcomes.md:48`, O6). The v4 import re-joined the garment but kept the
hood; the exact post-v4 hood face count is `UNVERIFIED` (the O6 count predates the import).

**Skin weights, measured this session.** Headless Blender 5.2.1 import of
`Art/GN_Grandpa_v43.fbx` (2,393,500 B — the source of the current asset, `b7f214f`), selecting
only the `GN_Cloth` material slot (index 2):

| Band | Verts | Dominant bone per vertex |
|---|---|---|
| all cloth | **16,631** | — (z 12.728 – 181.865 cm) |
| **z ≥ 147 cm** (hood + collar) | **5,984** | **head 3,873** · clavicle.L 978 · clavicle.R 989 · neck 144 |
| **z ≥ 160 cm** (upper hood) | **4,155** | **head 3,873** · clavicle.L 140 · clavicle.R 142 |
| **z ≥ 170 cm** (hood crown) | **3,072** | **head 3,072 — 100 %** |

There are **no `jaw`, arm, or spine influences on the cloth at all** — the hood is a clean
two-anchor system: **crown → `head`**, **collar band (147–160) → the clavicles**. The rig has
23 vertex groups / 24 bones and **no hood bone** (measured: `groups` list in the same run;
`ARCHITECTURE.md:588-590`).

**What this means mechanically — and the caveat the prior ruling did not have.** The gate
`CAP_HOOD_RULING.md:221-228` said was *"the single thing standing between Option A and 'ship
it'"* — *"verify the hood's vertex weights are on the `head` bone"* — is now **measured and it
passes for the crown**. But the *face plate* is also `head`/`jaw`-rigged, so a head rotation
moves **the face and the hood crown together**; the only differential is the clavicle-anchored
collar. Whether a head tilt therefore *lifts the brim off the brow* or merely *shears the hood
while the face tilts with it* is **`UNVERIFIED`** — it depends on the shell's shape under
linear-blend skinning and can only be settled by a render (§3.2, Option HOOD).

**Current shipped look** (post-w300): the cloak is now a measured flat charcoal, not white —
`GN_Cloth` base linear `0.040915, 0.040915, 0.048172` (sRGB 57,57,62), metallic `0.0`,
roughness `0.9`, specular `0.15`, `MSM_CLOTH`, `BLEND_OPAQUE`
(`w300_cloak_and_196cm_2026-11-23.md:44-60`). The white frames in `w299` are historical (the
material changed the next day, `fabf85f`). The shipped frame
`Research/evidence/w300_ship_front_196cm.png` shows the black pointed hood and two emissive eyes.

### 2.4 The mesh's materials

| Slot | Material | Size | Known state |
|---|---|---|---|
| 0 | `GN_Face` | 21,186 B | `MSM_DefaultLit`, **no Normal input**; a flat photographic card with a visible centre seam (`AGENTS.md:707` P1-5; `w167…:394-397`) |
| 1 | `GN_Metal` | 16,147 B | endoskeleton reads; not gated by this ruling |
| 2 | `GN_Cloth` | 11,921 B | flat charcoal after `fabf85f` (above); **`BLEND_Opaque`**, so the masked tatter pass is impossible by blend mode (`AGENTS.md:707`) |

Mapping from the asset (not inferred): `_staging/w98_mesh_materials.json` — slot 0
`/Game/GN_Character/GN_Face`, slot 1 `GN_Metal`, slot 2 `GN_Cloth`; one clothing entry
`…:ChaosClothAssetSKMClothingAsset_0`. The cloth is bound to **section 2**; `w167:401-403`
records **three duplicate cloth wrappers** on the mesh, only one bound.

### 2.5 "Is there any hood mesh under `Content/`?" — the searches, with counts

**By name** (0 hoods; 10 irrelevant hits):

```
find Content -iname '*hood*' -o -iname '*капюш*' -o -iname '*cap*' -o -iname '*кепк*'
```
→ **10 paths, 0 hoods**: six `SM_Park_Hydrant__fire_hydrant_cap_*`, one
`SM_FacAAA_modular_fire_escape`, one `SM_Tower_VentCap`, two `CS_FINALE_Escape_Dawn`
(music beds). No cap asset, no hood asset.

**By class / by string** (all 669 `.uasset` under `Content/`, 565,480,397 B read):

```
python: for every Content/**/*.uasset, count files containing b'ChaosClothAsset' / b'Hood' / b'GN_Hood'
```
→ **`ChaosClothAsset` in 3 files**: `CA_GN_Cloak.uasset`, `GN_Grandpa_v43.uasset`,
`GN_Grandpa_v43_probeA.uasset`. **`Hood` in 0 files; `GN_Hood` in 0 files.**
No standalone hood mesh, no hood-named node, no second character mesh.

**Instrument limit:** a byte scan cannot prove the *absence* of a hood-shaped static mesh under
an unrelated name. What it does prove: there is no hood asset by name or by the cloth class, and
the only character meshes are the `GN_Grandpa*` family listed in §2.1.

---

## 3. The options, costed

Naming is this brief's; the mapping to `CAP_HOOD_RULING.md`'s A–E is given so the two documents
can be read together.

### 3.1 Option CAP — the GDD-literal cap, as a new prop
*Prior ruling's Option B (and C is its "cap on a hook" variant).*

**What the beat becomes:** he lifts a flat cap (кепка) off his head — or takes one from a hook by
the door — and holds it. **The object does not exist anywhere**: no cap mesh, no cap material, no
cap in `Art/` (searches §2.5; `find Art -iname '*cap*'` → 0).

**What it requires, in order:**

1. **Blender lane** — model a period flat cap (~hundreds of verts), export FBX. It has no
   reference asset; the only description is the superseded §3 text «кепка "почти отвалилась"»
   (`GDD.md:110`).
2. **Editor import lane** — a static mesh asset + a material. Reuse `GN_Cloth` (now charcoal) or
   make a fourth material.
3. **An attach/animation mechanism.** The live threat is **not** a Sequencer binding — the
   endpoint only creates a camera cut (`design_cs03.md:79-84`; `CUTSCENE_SPECS.md:326-332`), and
   the spawnable-Grandpa route is priced as high and partly `UNVERIFIED`
   (`design_cs03.md:309-326`). The cheapest shipping path is a C++ seam that spawns a cap
   component on the threat's `head` socket and reparents it to `hand.R` at the beat — new code,
   a new AnimSequence for the hand, and a test.
4. **Cloth re-bind: not required** *if* the cap stays a separate actor. **Required** if the cap
   is joined into `GN_Grandpa_v43` (a fourth slot) — which also means a mesh re-import and
   therefore re-opening the cloth bind and the four AnimSequences.
5. **Sequencing:** a mesh re-import must ride the pending **units-fix re-import**
   (`Art/GN_Grandpa_v43_unitsfix.fbx` is produced and validated 17/17 but **not imported** —
   `_staging/roadmap/blender_grandpa_units.md:16-22`, `:246-288`), or it doubles that work.

**Dependencies:** Blender + editor import + C++ + animation + (if joined) re-import and cloth
re-bind. **The most expensive option by lane count.**

**Design risk (the larger one):** §8 says the hooded cloak is «единственная "одежда"» — *the only
clothing*. A cap is a second garment, and §3's precedence rule (`GDD.md:103`) exists precisely to
stop §3-era design overriding §8. A cap *under* the hood is also physically odd; a cap *over* it
is a second hat. The prior ruling's Option C (a cap on a hook, belonging to the dead grandfather)
dodges the "second garment" objection at the cost of adding lore the GDD does not state
(`CAP_HOOD_RULING.md:159-168`).

**Risk to the CS_03 eyes-bar shot:** **low measurement risk, high narrative risk.** The hood
stays on, so the `clearly = "the hooded figure is unambiguously readable"` taxonomy still holds
(`design_cs03.md:96-99`). But the beat reveals a *cap*, not the face: the "for a second it is
just an old man" read depends on the **face**, which §8 itself names as the payload
(«Контраст "знакомое лицо на НЕ-теле" — весь хоррор образа»). A cap over a hood may read as a
costume change, not a reveal.

**Smallest verifiable acceptance test:** a headless test that the cap component exists and
reparents `head`→`hand.R` at the beat (a field assertion that can fail), **plus one PIE frame**
at the CS_FINALE station, opened with native `Read`, showing the cap off the head and the face
lit. The frame is the acceptance; the asset existing proves nothing about the beat.

### 3.2 Option HOOD — push the existing hood back (animation, no new geometry)
*The prior ruling's Option A and its recommendation.*

**What the beat becomes:** he tips his head back (and/or the neck); the hood crown, which is
**100 % `head`-weighted above z 170**, rotates with it while the clavicle-anchored collar stays —
and the brow is exposed. No new asset, no new bone, no cloth change.

**What it requires:**

1. **One AnimSequence**, e.g. `GN_TurnHeadBack` — 3 keys on the existing `head` bone (plus
   optionally `neck`). Authorable in the UE editor (create an AnimSequence on
   `GN_Grandpa_Skeleton`, add a bone track) or in Blender as a fifth action. **No re-import is
   required for the editor route.**
2. **A way to play it on the live threat.** The existing `PlayAnim` is C++-only
   (`GNThreat.h:226`, call sites `GNThreat.cpp:1644`/`:2038`). The cheapest shipping mechanism
   is the **staged-hold seam already designed for P1-4**
   (`_staging/roadmap/design_cs03.md:192-307`): pin the threat, `PlayAnim(HoodBack)`, release on
   every exit. That seam is **not built** — it is P1-4's recommended work anyway.
3. **One light cue on the face** — the prior ruling's §4.1 argument: the beat reads only when the
   dawn key reaches the face the hood was shadowing (`CAP_HOOD_RULING.md:219`, `[PROPOSED]`).
4. **Sequencing with the units fix:** if the units-fix re-import lands, the four existing
   AnimSequences are re-imported anyway (`blender_grandpa_units.md:265-267`); authoring the new
   clip before that re-import risks re-doing it. Do the two together or author after.

**Dependencies:** animation lane + the staged-hold C++ seam + a light cue. **No Blender
requirement, no mesh re-import, no cloth re-bind** — the hood is not in the sim (the `head`/`jaw`
ban is a test contract for the *sim sheet*, not for the skeleton's rigid skinning;
`w167…:49-51`).

**The measured support, and the measured caveat:**

- Support: the crown is **100 % head-weighted** (3,072/3,072 verts above z 170), and the cloth has
  **zero jaw influences** — so a head rotation deterministically moves the crown.
- Caveat: the **face plate is also `head`/`jaw`-rigged**, so the face tilts with the crown. The
  only relative motion is the **clavicle-anchored collar** (1,967 of the 5,984 hood-band verts).
  Whether that produces a clean "brim lifts off the brow" or a rubbery shear of a **closed shell**
  (O6: 0 boundary edges) is **`UNVERIFIED`**. The prior ruling's gate ("are the hood weights on
  head?") is necessary but **not sufficient**: it does not test the direction of the reveal.

**Risk to the CS_03 eyes-bar shot:** **direct and high — but confined to the shot that contains
the beat.** The bar's own label is `clearly = "the hooded figure is unambiguously readable"`
(`design_cs03.md:96-99`); a hood-off beat changes that label mid-shot, and the emissive-eye
contrast argument (`CAP_HOOD_RULING.md:249-275`: hood-on eyes = horror, hood-off at dawn = grief)
is `[PROPOSED]` and its "is the emissive a Sequencer-drivable scalar" question is `UNVERIFIED`.
The existing AFTER1/AFTER2 receipts do **not** cover this beat: they measure the **11 s
`CS_03_Dawn`** cut, a static wide shot (`design_cs03.md:79-84`, `:179-186`), while the headwear
beat is **8 s of the 90 s design** (`CUTSCENE_SPECS.md:340`). A hood-off shot needs its own
render and its own eyes/readability verdict — the bar is not inherited.

**Smallest verifiable acceptance test:** **one PIE frame** at the CS_03 station with the head
tilted, opened with native `Read`, showing the hood back and the brow **clearly** exposed with no
visible shear; plus a headless test that the AnimSequence exists and its `head` track has keys.
The render is the gate; the weights are already measured.

### 3.3 Option RIG — make the hood move relative to the skull deterministically
*The prior ruling's shape-key and add-a-bone rows, plus "separate hood mesh"; this is the
reliable version of HOOD.*

**What it requires (any variant):**

- **Hood bone** — a new bone in the Blender rig, weight-painted to the hood → FBX re-export →
  UE re-import → **all four AnimSequences rebake** → **cloth re-bind and constraint re-author**
  (`blender_grandpa_units.md:265-272`: *"whether the existing cloth asset survives a skeleton
  ref-pose change is UNVERIFIED"*). Permanently changes the 24-bone skeleton.
- **Blend shape / morph target** — bake a "hood back" shape key in Blender → re-export → re-import
  (morph targets on the skeletal mesh). Same re-import; no skeleton change; a Sequencer morph
  curve is a normal track (`CAP_HOOD_RULING.md:114`).
- **Separate hood mesh** — extract the hood shell from the joined mesh, re-import the body
  **without** it, and drive the hood as a separate skeletal/static mesh on the head. The most
  assets, and the body re-import again.

**Dependencies:** Blender rig + re-export + UE re-import + animation rebake + cloth re-bind.
**Highest asset cost; the only option that guarantees a true relative slide.** It should ride the
pending units-fix re-import — one re-import, not two — which is the one real cost saver.

**Risk to the eyes-bar shot:** as HOOD, but deterministic: a hood bone can be keyed to slide the
brim clear of the brow regardless of the face's rig. Still requires the same one-frame render
gate, and it moves the whole clothing chain (re-bind), so the CS_03 cloth state must be re-proven
after it (`SimConstraintsAreAuthored` green).

**Smallest verifiable acceptance test:** headless — the new bone/morph exists and the hood
vertices carry it (measured from the re-imported asset), and `SimConstraintsAreAuthored` is green
after the re-bind; then the same one PIE frame as HOOD.

### 3.4 Option LIGHT — no headwear beat; amend the GDD
*The prior ruling's Option E, its fallback.*

**What the beat becomes:** he stops at the threshold. Nothing comes off. The camera pushes in,
the dawn key finds the face, and the face is just a face for a second.

**What it requires:** documentation only.

- `GDD.md:79`, `:208`, `:227` — «снимает кепку» → the lighting-only beat (owner's own document;
  AGENTS' topic index says *"Story and lore — do not rewrite"*, so this edit is exactly the
  owner's to make).
- `Research/CUTSCENE_SPECS.md:326-332`, `:340` — shot 3 rewritten from the headwear beat to the
  light/face beat; `:354`, `:448` — the blocker row closed.
- `docs/ROADMAP.md:233` P1-3 closed; `docs/topic/horror-mechanics.md:152` updated (and `:151`'s
  mis-attribution fixed); `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md:689` etc. unblocked.
- `Research/CAP_HOOD_RULING.md` marked ruled; this brief marked ruled.

**Dependencies:** none. No Blender, no cloth, no animation, no C++, no editor.

**Risk to the CS_03 eyes-bar shot:** **zero render change.** The hood stays on, the existing
`clearly` taxonomy still holds, and the P1-4 re-shoot measures exactly what it measures today.
The cost is narrative: the physical gesture that says *the night is over* is deleted, and
`GDD.md:29` wants *a moment*. The prior ruling calls this *"worse than A on drama"* — a lighting
change is not a gesture (`CAP_HOOD_RULING.md:180-189`).

**Smallest verifiable acceptance test:** a grep gate — `снимает кепку` = **0** in `GDD.md` and in
`CUTSCENE_SPECS.md` — and shot 3's spec names the light/face beat. No render is required for the
ruling itself; the shot's eventual render is the normal CS_FINALE gate.

### 3.5 Summary

| | CAP (new prop) | HOOD (existing hood, animation) | RIG (bone/morph/separate mesh) | LIGHT (amend GDD) |
|---|---|---|---|---|
| New art | **cap mesh + material** | none | hood bone / morph / mesh | none |
| Blender lane | **yes** | optional (editor route exists) | **yes** | no |
| Mesh re-import | only if joined | **no** | **yes** | no |
| Cloth re-bind | only if joined | **no** | **yes** | no |
| Animation | hand/cap clip | **1 head clip (3 keys)** | rebake 4 + new clip | none |
| C++ seam | cap attach/reparent | staged hold (P1-4's own work) | staged hold | none |
| §8 honesty | ❌ contradicts «единственная одежда» | ✅ adds nothing | ✅ adds nothing | ✅ adds nothing |
| Eyes-bar risk | low (hood stays) / narrative | **high, render-gated** | high, render-gated | **zero** |
| Smallest gate | 1 PIE frame + attach test | **1 PIE frame + track test** | asset test + cloth gate + frame | **grep** |

---

## 4. The eyes-bar shot (CS_03 / CS_FINALE) — what each option risks, and what it does not

**The bar, unchanged since 2026-10-16** (`_staging/roadmap/design_cs03.md:109-112`):

```
eyes_clearly      >= 17
eyes_incl_slivers >= 20
```

**The taxonomy** (`design_cs03.md:96-99`): `clearly` = *"the **hooded figure** is unambiguously
readable as a figure"*; `sliver` = a limb/antenna only. **The bar is written about a hooded
figure.**

**State of record** (`design_cs03.md:117-120`): AFTER1 **PASS 24/29 of 32**; AFTER2 **FAIL
~5/42**. The last full count is AFTER2; nothing has been re-shot since. The cloth material has
since been darkened (`w300`, 2026-11-23) and the solver repaired (E1, 2026-12-07), but **no
CS_03 render exists after 2026-10-13** (`design_cs03.md:28`, `:560-567`).

**The P1-3 / P1-4 relationship, stated precisely so the owner does not conflate them:**

- **P1-4** is the verdict on the **existing 11 s `CS_03_Dawn`** asset — a static wide shot, camera
  at `(1550,60,415)`, threat 12–15 m away (`design_cs03.md:79-84`, `:179-186`). It has **no
  headwear beat**; neither CAP nor HOOD nor LIGHT changes what that re-shoot measures *today*.
- **P1-3** gates the **future 90 s `CS_FINALE`**, whose shot 3 is an **8 s locked-off close-up**
  of head and shoulders (`CUTSCENE_SPECS.md:340`). That shot does not exist in the 11 s asset.
- **Consequence:** whichever option is ruled, shot 3 will need its **own** render and its **own**
  readability verdict. The eyes bar's `clearly` label is a statement about a **hooded** figure;
  HOOD and RIG deliberately change that, so they must not inherit the current bar's receipts —
  they need a fresh count. CAP and LIGHT leave the taxonomy intact.

**The one thing that is already measured and helps every option:** the cloak is now charcoal, not
white (`w300_cloak_and_196cm_2026-11-23.md:44-60`), and the solver constraints are repaired
(E1). The "giant chrome" suspicion that motivated part of the AFTER2 failure
(`design_cs03.md:74-75`) is therefore two fixes old; the re-shoot is still required, but it is
not measuring the same asset the failure did.

---

## 5. What the ruling unblocks

| Blocked item | Where | Unblocked by |
|---|---|---|
| `SEQ_CS_FINALE` shot 3 — **8 s of 90** | `CUTSCENE_SPECS.md:326-332`, `:340` | any ruling |
| Levels spec `CS_FINALE.1` — *"the blocking beat, currently TBD"* | `LEVELS_TOWER_HOMEDAWN_SPEC.md:689` | any ruling |
| Build-order T4.1 → T2.4 and `SEQ_CS_FINALE` | `BUILD_ORDER.md:314-320` | any ruling; RIG also changes T2.4's cloth work |
| W11-A4 *"CS_FINALE after the cap ruling"* | `docs/ROADMAP.md:274` | any ruling |
| P1-3 itself | `docs/ROADMAP.md:233`, `:277-278` | the owner |

**Build order while the ruling is pending:** shots 1, 2 and 4–8 of `CS_FINALE` are independent of
it (`CUTSCENE_SPECS.md:332` recommends exactly this). Shot 3 is the only hole.

---

## 6. Recommendation

> **Rule HOOD conditionally** — authorize **one render test** of the head-tilt before committing
> to it; **fall back to LIGHT** if the render does not clearly expose the brow; reserve **CAP**
> for an owner who requires the GDD-literal object and accepts the §8 contradiction, and **RIG**
> only if a guaranteed relative slide is required and the re-import + cloth re-bind is worth it.

Why this one, with the corrected facts:

1. **The prior ruling's gate now passes, but it was the wrong gate.** The hood crown is 100 %
   `head`-weighted (measured this session), so a head rotation *does* move it. But the face is
   `head`-rigged too; the reveal depends on the clavicle-anchored collar lagging, which is a
   **render question**, not a weight-table question. One frame settles it.
2. **HOOD costs one AnimSequence and reuses work P1-4 already needs** (the staged-hold seam). No
   new asset, no re-import, no cloth re-bind.
3. **LIGHT is a real fallback, not a failure.** It is zero cost, zero render risk, and it keeps
   §8 exactly. Its only loss is the gesture.
4. **CAP is the only option that contradicts the GDD's own signed-off design** (§8's «единственная
   одежда» + `GDD.md:103`'s precedence rule) **and** the most expensive by lane count. It should
   not be chosen by default.
5. **RIG is the reliable version of HOOD and should ride the pending units-fix re-import** — one
   re-import instead of two. It is the right answer only if the head-tilt render fails and a
   hood-off beat is still wanted.

---

## 7. `UNVERIFIED` register

| # | Item | Status / the check that settles it |
|---|---|---|
| 1 | The **visual direction** of the head-tilt reveal (brim lifts vs. shell shears) | **`UNVERIFIED`.** One PIE render of the head clip at the CS_03 station, native `Read`. |
| 2 | The **imported asset's** hood weights match the FBX | **`UNVERIFIED`** (the measurement §2.3 is file-side). Check: read `GN_Grandpa_v43`'s vertex weights in the editor, or trust the import (weights are not edited after import). |
| 3 | The **post-v4 hood face/vert count** | **`UNVERIFIED`.** The O6 count (12,744 / 6,372) predates `b7f214f`. Check: per-material polygon count on the current FBX/asset. |
| 4 | The emissive-eye scalar is **Sequencer-drivable** | **`UNVERIFIED`** (`CAP_HOOD_RULING.md:275`). Check: the `GN_Face` material graph for a scalar parameter. |
| 5 | The **staged-hold seam** exists | **Not built** — design only (`design_cs03.md:192-307`). It is P1-4's recommended work. |
| 6 | `CA_GN_Cloak` survives a **skeleton change** (needed only by RIG) | **`UNVERIFIED`** (`blender_grandpa_units.md:268-272`). Check: re-import, re-bind, `SimConstraintsAreAuthored` green. |
| 7 | The **cap** has any reference asset | **None** — must be modeled; only the superseded §3 text describes it (`GDD.md:110`). |
| 8 | A hood/капюшон-shaped mesh exists under another name | **Not proven either way** by a byte scan; the name search and the class scan found none (§2.5). |
| 9 | The ruling itself | **The owner's.** This document is a proposal. |

---

## 8. The exact question the owner must answer, in one sentence

> **Which headwear beat ships in `CS_FINALE` — the GDD-literal cap as a new prop (Option CAP),
> the existing hood pushed back by a head animation (Option HOOD, one render gate), or no
> headwear beat at all with the GDD amended to a lighting-only moment (Option LIGHT)?**

*End of brief. Written 2026-12-07 by the P1-3 decision-support lane. No `Source/`, `Config/`,
`Content/`, `Audio/`, `Art/` or `.uproject` file was touched; no editor, build, UBT, commit, or
Blender project write was performed. The one Blender invocation imported the shipped FBX
read-only and printed weight statistics; it wrote no project file.*
