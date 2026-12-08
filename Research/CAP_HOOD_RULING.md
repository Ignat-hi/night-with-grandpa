# THE CAP/HOOD CONTRADICTION — analysis and recommendation for LO

> ## ⚖ RULED 2026-12-08: HOOD
> The owner ruled **Option A — the hood falls back** (`_staging/roadmap/owner_rulings_2026-12-08.md` #2): the existing hood is pushed back by a one-clip head-tilt animation, gated by **one PIE render at the `CS_FINALE` station**; **LIGHT is the recorded fallback** if the brow does not clearly clear; **RIG only if HOOD's render fails** and a hood-off beat is still wanted. **CAP was not chosen** — it contradicts §8 «единственная "одежда"» and is the most expensive. The GDD's three «снимает кепку» lines are amended to «откидывает капюшон» (`GDD.md:79`, `:208`, `:227`). The analysis below is kept exactly as written; ⚠ its GDD pointers are pre-rewrite (`:29`/`:53`/`:61`/`:145`/`:156`/`:162` now read `:79`/`:103`/`:111`/`:197`/`:208`/`:227`) and its §4.2 gate is now measured — the hood crown is **100 % `head`-weighted above z 170 cm** (`p1_3_cap_ruling_brief.md` §2.3), so the open question is the render, not the weights.

> **This gates the ending of the game.** `GDD.md` §10 and §11 both build the finale on Grandpa removing an object that `GDD.md` §8 deleted from his character design. It is a one-line design decision with a large technical tail, and it is **the reason `SEQ_CS_FINALE` cannot be authored** (levels spec §3.9, §5 Phase 6.2, §7.1 item 1).
>
> **I do not own this decision. This document is a proposal for LO to rule on.** The previous spec agent (levels spec §3.1) also declined to decide and recommended Option A. **I reach the same recommendation, and I add the technical analysis that was missing** — because the previous version's cost note ("animation on the existing hood mesh; no new asset") was hand-wavy in a way that matters: **there is no hood bone, and the hood is not a separate object in UE.**

**Author:** Agent 7, wave 2 (2026-09-25). `GDD.md` was not edited.

---

## 1. Every passage bearing on headwear, quoted

**Five passages. Three delete the cap, two build the finale on it.**

### 1.1 §8 — the design that deletes the cap

GDD §8 (`GDD.md:145`), the operative sentence, verbatim:

> **RU:** Обновление образа: Дед больше не «человек в ватнике». Теперь он **эндоскелет в капюшоне** — по мотивам Stitchwraith (Fazbear Frights): тощий серебристо-серый металлический скелет, сшитый из разнородных частей (сапожная мастерская: крюки, шилья, оснастка станков 1979-го вместо «мышц»), **чёрный плащ-капюшон (оставшийся от ватника — единственная «одежда»)**, и вместо маски-черепа — **лицо с antag.png**: родное лицо деда, натянутое на металлический каркас, мокрое, с белыми глазами без зрачков. **Контраст «знакомое лицо на НЕ-теле» — весь хоррор образа.**
>
> **EN:** Updated image: Grandpa is no longer "a man in a jacket". He is now an **endoskeleton in a hood** — on Stitchwraith (Fazbear Frights) lines: a thin silver-grey metal skeleton sewn from mismatched parts (the cobbler's shop: hooks, lasts, 1979 machine fixtures instead of "muscles"), a **black hooded cloak (left over from the jacket — the only "clothing")**, and instead of a skull mask — **a face from antag.png**: grandfather's own face, pulled over the metal frame, wet, with white eyes and no pupils. **The contrast of "a familiar face on a NOT-body" is the entire horror of the image.**

**Three facts from that paragraph, and all three matter:**
1. **«капюшон»** — a hood/cowl. **There is no кепка (cap/peak cap) anywhere in §8.**
2. **«единственная "одежда"»** — *the only clothing*. That is a closed statement. A cap would be a second garment.
3. **«Контраст "знакомое лицо на НЕ-теле" — весь хоррор образа»** — *the familiar-face-on-a-not-body contrast IS the whole horror of the image.* **§8 puts the load on the FACE, not the hat.**

### 1.2 §3 — the superseded section that also removes it, and says so

GDD §3 (`GDD.md:61`), verbatim:

> **RU:** **Не сохранилось:** ватник, кепка, 190 см.
> **EN:** **Did not survive:** the jacket, **the cap**, 190 cm.

**And §3's own header (`GDD.md:53`) states the precedence rule explicitly:**
> **RU:** Там, где §3 и §8 противоречат друг другу, **побеждает §8**.
> **EN:** Where §3 and §8 contradict each other, **§8 wins.**

**So §3 → §8 is a signed-off, twice-stated deletion of the cap.** This is not an oversight. It was a decision, written down twice, with a precedence rule attached.

### 1.3 §1 — the first statement of the finale beat, in the original 3-phase story arc

GDD §1 (`GDD.md:29`), verbatim:

> **RU:** **Фаза 3 — «Утро» (финал).** Рассвет сквозь окна цеха. Дед останавливается на пороге, **снимает кепку**, и на секунду это снова просто старик, который шёл проверять карусели. Он уходит в дождь. Игнат остаётся. Титры.

**EN:** *Phase 3 — "Morning" (finale). Dawn through the shop windows. Grandpa stops at the threshold, **takes off the cap**, and for a second it is just an old man again, the one who went to check the carousel. He walks away into the rain. Ignat stays. Credits.*

⚠ **This is the oldest layer of the text and it predates §8 entirely.** §1's Фаза 3 is also superseded as a *phase* (it is the level now called Фаза 4 / «ДОМ», per §10 — see `BEAT_SHEET.md` §3). **But nobody rewrote its sentence.** That is the mechanism of the bug: **the finale beat was written in §1, then §8 changed the character, and §10 and §11 were written afterwards by copying §1's sentence forward without re-reading §8.**

### 1.4 §10 — the beat restated, in the new finale level

GDD §10 (`GDD.md:156`), verbatim:

> **RU:** Финал: 6:00, **Дед снимает кепку у подъезда** (эндоскелет на секунду снова «просто старик»), уходит в дождь. Титры.
>
> **EN:** Finale: 6:00, **Grandpa takes off the cap at the entrance** (the endoskeleton for a second again "just an old man"), walks away into the rain. Credits.

### 1.5 §11 — the beat restated a third time, as a cutscene instruction

GDD §11 (`GDD.md:162`), verbatim:

> **RU:** **CS_FINALE (~90с):** дождь стихает → **Дед у подъезда снимает кепку** → уходит в парк → карусель останавливается → Игнат в окне → рассвет → титры.
>
> **EN:** **CS_FINALE (~90 s):** the rain eases → **Grandpa at the entrance takes off the cap** → walks away to the park → the carousel stops → Ignat at the window → dawn → credits.

### 1.6 Summary of the conflict

| Passage | Says | Status |
|---|---|---|
| §3 `GDD.md:61` | «**Не сохранилось:** … кепка» | superseded by §8 by §3's own rule |
| §8 `GDD.md:145` | hooded cloak, «**единственная "одежда"»** | **FINAL** |
| §1 `GDD.md:29` | «снимает кепку» | oldest layer, not updated |
| §10 `GDD.md:156` | «Дед снимает кепку у подъезда» | written after §8, copied from §1 |
| §11 `GDD.md:162` | «Дед у подъезда снимает кепку» | written after §8, copied from §10 |

**Three survivals of one stale sentence against two explicit deletions.** §8 wins on the GDD's own precedence rule (§3:53) — **but the finale is a load-bearing beat and it cannot simply be deleted without a replacement.** That is why this needs LO and not an agent.

---

## 2. The technical reality — what `GN_Grandpa` actually is in UE

**This is the part the previous analysis got wrong, and it changes the cost table.**

`AGENTS.md` §3.4 and `Research/aaa_detail_execution_plan.md:8-9`, both consistent:

> `(271k verts, 24 bones, 21 skin groups, 3 material slots: GN_Face / GN_Metal / GN_Cloth), Stitchwraith-style endoskeleton in black tattered hood, 189 cm tall (import scale 1:1 verified)`

And `Content/GN_Character/GN_Grandpa.uasset` is **77,400,936 bytes** — one merged skeletal mesh.

### 2.1 Three facts that decide the cost table

**① There is no hood bone.**
The 24 bones are, per `AGENTS.md` §3.2: `root / pelvis / spine_01-03 / neck / head / jaw` (8) **plus** `.L`/`.R` pairs of `clavicle / upperarm / forearm / hand / fingers / thigh / shin / foot` (8 pairs = 16). **8 + 16 = 24. ✓** **Not one of them is a hood, a cape, a cloth, a rim, or a strap.** The hood is a *mesh region* weighted into those bones — one of the 21 skin groups.

**Consequence:** you cannot "animate the hood" directly, because there is nothing to animate. **Any** hood-specific motion requires **adding a bone**, which requires a re-export.

**② The hood is not a separate object in UE.**
`AGENTS.md` §3.4 records the render family: `joined_front` / `joined_walk_f1` / `joined_grab_f14` on 14.09 20:21, annotated «**первый join**» (the first join), followed by `joined2_*` at 21:10. **`GN_Hood` and `GN_Cloak` exist as objects in the Blender scene** (`Art/WIP/GN_Endo_v40.blend`, per `AGENTS.md` §3.2) **but they were joined into the single mesh before the FBX export that produced `GN_Grandpa.uasset`.** The three UE material slots are `GN_Face` / `GN_Metal` / `GN_Cloth` — so the hood survives in UE as a **material slot region inside one mesh**, not as an actor or a component.

**Consequence:** there is no "hide the hood component" and no "swap the hood mesh in place" available today. It is one mesh, 271k verts, 77 MB.

**③ A re-import is not free — and it sets a landmine.**
`aaa_detail_execution_plan.md:323-329`, verbatim:

> *1. **Cloth paint binds to the current SkeletalMesh import.** Any re-import of GN_Grandpa (Option B bevel re-export in M1) invalidates the Chaos Cloth painted weights → re-paint from [scratch].*

**Consequence:** every option that touches the mesh **re-opens todo #15** (Chaos Cloth, unbuilt). **Today that costs nothing — #15 has not been done, so there are no weights to lose.** **Tomorrow it costs a full re-paint, and the option chosen here becomes a constraint on whoever builds #15.** That is the real cost of "just re-export the mesh": it is cheap now and expensive in one specific, known, near-term future.

### 2.2 What each technical mechanism actually costs

| Mechanism | What it requires | Asset cost | Cloth cost | Sequencer-controllable? | Verdict |
|---|---|---|---|---|---|
| **Blend shape / shape key** | Bake a "hood back" shape key in Blender → re-export the same FBX → re-import. 271k verts × 2 shapes, ~77 MB. | **1 re-import** | **Re-opens #15** | ✅ **Yes — a shape-key curve is a perfectly ordinary Sequencer track** | Expensive, controllable |
| **Add a hood bone** | New bone in the Blender rig → re-export → re-import. Bone weights, and the new bone needs a weight paint. | **1 re-import** | **Re-opens #15** | ✅ Yes — bone rotation track | Same cost as above, and it permanently changes the skeleton |
| **Cloth sim** | Todo #15: Chaos Cloth config on the SkeletalMesh section, LOD0 only, painted stiffness (max at shoulders/chest, zero at hem/hood edge), a frustum motion gate, **PIE to tune**. | None | **Builds #15** | 🔴 **NO — see below** | **Unusable as a beat** |
| **Mesh swap at a frame** | Author a hoodless variant in Blender → export → import a **second** skeletal mesh (~77 MB, plus a skeleton/PhysicsAsset decision) → a component swap at runtime. | **1 new ~77 MB asset** | Re-opens #15 on both | ⚠ Possible, but the swap frame is a hard cut | Most expensive |
| **`head` bone rotation** | **A new AnimSequence on the existing 24-bone skeleton.** No mesh change, no re-import, no new asset. | **None** | **None** | ✅ Yes — the most ordinary Sequencer track there is | **Cheapest, by an order of magnitude** |

**The cloth row is the one that needs a sentence, because it looks like the obvious answer and it cannot work.**

A cloth simulation is stochastic and continuous. **You cannot key "the hood falls back at frame N" on a sim.** What a sim can do is produce a *consequence* of a keyed motion — he tips his head, and the hood slides back because cloth does that. **That is a beautiful result and it is the wrong tool for a cutscene**, because:

1. It needs PIE, not a Sequencer preview, to see. **The Sequencer agent would be authoring blind** — and `CUTSCENE_SPECS.md` §7.1 shot 3 is 8 seconds of a locked-off close-up.
2. It needs todo #15 built first, and #15 is not started and is itself blocked on #6 structure being signed off (`aaa_detail_execution_plan.md:317-336`).
3. It needs the actor in frustum to simulate. In this shot he is a **locked-off close-up** — maximally in frustum, so it *would* run, which means an untuned sim would be visible in the game's most important 8 seconds.

**Cloth is the wrong tool because the beat is a *performance*, and a performance needs to be authored.**

---

## 3. The options

Five, not three. The previous spec agent listed A/B/C; I add D and E, because E is free and D is the option people reach for by instinct, and both deserve to be priced.

### Option A — **the hood falls back** ⭐ *recommended*

**The beat becomes:** he tips his head back — and the hood, which is weighted to `head`, comes off the brow with it. For one second the endoskeleton is just an old man's face on a metal frame.

| | |
|---|---|
| **Narrative cost** | **Almost none, and it may be better than the cap.** The GDD's own stated payload is the face: §8 «**Контраст "знакомое лицо на НЕ-теле" — весь хоррор образа**». The cap was never load-bearing; it was a symbol. **The hood falling back is the same symbol** — and it is arguably *better*, because the hood is the thing that makes him a costume, and shedding it is what makes him a man again. |
| **Technical cost** | **One new AnimSequence** (`GN_TurnHeadBack` `[PROPOSED]`, 3 keys on the existing 24-bone `head` bone) **plus one lighting cue.** No re-import, no blend shape, no new bone, no cloth, no second mesh, no #15 landmine. |
| **Honesty to §8** | **Perfect.** Nothing is added to the design. |
| **Honesty to §10/§11** | **Partial** — «снимает кепку» becomes «откидывает капюшон». One word changes. |
| **Risk** | The hood's skin weights must actually be on `head` and not solely on `neck`/`spine_03`, or a head rotation will not move it. **`UNVERIFIED`** — it is one of the 21 skin groups and I have not read the weight paint. **This is a 10-minute check in Blender and it is the single thing standing between this option and "ship it".** |

### Option B — **a flat cap is reinstated as a prop**

**The beat becomes:** he lifts a cap out from under the hood, holds it, lowers it.

| | |
|---|---|
| **Narrative cost** | **High.** §8's «единственная "одежда"» is a closed statement and this reverses it. §3's precedence rule (`GDD.md:53`) exists precisely to stop §3-era design overriding §8, and this would do exactly that. **The design would be un-signed-off backwards.** |
| **Technical cost** | A new prop asset + a hand-held animation + a new slot on the 3-slot mesh (`GN_Face`/`GN_Metal`/`GN_Cloth`) — **which means a re-import**, and a `GN_Cloth`-material cap or a fourth material. **Most expensive option by asset count.** |
| **Honesty to §8** | **None.** It contradicts it outright. |
| **Note** | The previous spec agent ranked this "GDD-literal but reverses a signed-off design". I agree, and I would add: **it is the only option that makes the game's *own* supersession rule meaningless.** |

### Option C — **a period cap is already on a hook by the door**

**The beat becomes:** he takes *her grandfather's* cap off the hook beside the entrance and leaves it there.

| | |
|---|---|
| **Narrative cost** | **Medium, and it adds lore the GDD does not state.** GDD §1's story is about *Ignat's* grandfather. A second grandfather's cap at the entrance muddies exactly the relationship the ending depends on. Levels spec §3.1 noted this; I think it noted it too favourably. |
| **Technical cost** | A new prop (static, no skinning needed — it sits on a hook) **plus a small pickup/leave animation.** Cheaper than B because it never enters a hand. |
| **Honesty to §8** | **Technically yes** — Grandpa's clothing is unchanged; the cap belongs to a dead man on a wall. |
| **Verdict** | **The cleverest option and the one I am arguing against**, because it solves the contradiction by adding a *fourth* piece of design to a document that already has three mutually inconsistent layers. It also gives the player something to interact with in the finale, which invites a mechanic the GDD did not ask for. |

### Option D — **the hood settles because he stops moving** (physics)

**The beat becomes:** he stops. The hood, which was forward over his face while he walked, falls back under its own weight.

| | |
|---|---|
| **Narrative cost** | **Zero, and it is the most "true"** — it says the horror was the motion, and the stopping is what undoes it. This is the most thematically elegant of the five. |
| **Technical cost** | **Todo #15, Chaos Cloth — unbuilt.** Plus: it cannot be keyed, it needs PIE, and it will be visible in a locked-off close-up at the game's most important moment. See §2.2. |
| **Verdict** | **Right idea, wrong tool, wrong time.** It is Option A's *result* achieved by the most expensive and least controllable means. **The honest version of this beat is A: author the same result as an animation.** |

### Option E — **no headwear beat at all; light the face**

**The beat becomes:** he stops at the threshold. Nothing comes off. The camera pushes in, the dawn key finds the face, and the face is just a face for a second.

| | |
|---|---|
| **Narrative cost** | **The GDD beat is deleted.** «снимает кепку» becomes nothing. **The player loses the physical gesture that tells them the night is over.** |
| **Technical cost** | **Zero.** Not even a new AnimSequence. A camera push and a light change. |
| **Honesty to §8** | **Perfect** — it adds nothing. |
| **Verdict** | **This is the fallback if the hood's skin weights do not check out** (§Option A's risk), and it is genuinely stronger than B, C, or D on cost. **It is worse than A on drama** — a lighting change is not a gesture, and `GDD.md:29` wants a *moment*. **But it is the option to fall back to, and knowing that in advance is what makes A safe to attempt.**

---

## 4. Recommendation

> ### **RECOMMEND: Option A — the hood falls back.**
> ### Implemented as a `head`-bone keyframe on the existing 24-bone skeleton plus a lighting cue. No re-import, no cloth, no new asset, no new bone.
> ### **This is a proposal. It requires LO's ruling. It is not mine to decide, and `SEQ_CS_FINALE` stays blocked until it is made.**

**Why this one, defensibly:**

1. **It is the only option that satisfies both halves of the contradiction.** Options B and C satisfy §10/§11 and break §8. Options D and E satisfy §8 and lose the GDD's beat. **Only A keeps a physical gesture, changes one word, and adds nothing to the character.**
2. **§8 itself names the payload.** «Контраст "знакомое лицо на НЕ-теле" — весь хоррор образа» — the horror is the *face on a not-body*, not the hat. **A keeps §8's own thesis exactly and delivers the GDD's emotional beat.** B and C contradict the sentence that defines the antagonist.
3. **It is cheap in a way that matters this month.** One AnimSequence. **Everything else is either a re-import (re-opening todo #15) or an unbuilt dependency (#15 itself).** `CUTSCENE_SPECS.md` §7.1 recommends building the other 82 of 90 seconds now — **A is what makes the last 8 seconds a same-week job rather than a Blender-and-reimport job.**
4. **It is reversible.** If LO rules for B or C later, A is not wasted — the head-tilt sells the "he is just an old man" beat under any garment. **E is not reversible in the same way** (there is no gesture to re-add), which is why A is the recommendation and E is the fallback.
5. **It is honest about the GDD's own history.** The cap in §1/§10/§11 is a **stale sentence from a superseded section**, not a considered beat — §1 predates §8, and §10/§11 were written by copying it forward. **A honours the intent behind the sentence (the ritual drops its costume) while honouring the design that replaced it.**

### 4.1 The exact change it implies

One word, in two places. **Not applied — `GDD.md` is not my file to edit, and the docs lane has already made surgical edits this session.**

| Location | Current | Proposed |
|---|---|---|
| `GDD.md:29` (§1 Фаза 3) | «Дед останавливается на пороге, **снимает кепку**, и на секунду это снова просто старик» | «Дед останавливается на пороге, **откидывает капюшон**, и на секунду это снова просто старик» |
| `GDD.md:156` (§10) | «**Дед снимает кепку у подъезда**» | «**Дед откидывает капюшон у подъезда**» |
| `GDD.md:162` (§11) | «Дед у подъезда **снимает кепку**» | Дед у подъезда **откидывает капюшон** |

*«откидывает капюшон»* = *pushes the hood back* / *throws the hood back*.

⚠ **And one addition, which is the part that makes it a *performance* rather than a *state change*:** §8 says the cloak is black with roughness 0.85 (`AGENTS.md` §3.2), and a hood over a face means the face is in shadow. **Removing the hood puts the dawn key on the face directly.** That is the reason the beat reads — and it means the shot needs a **light cue on the face that only becomes possible because the hood is off.** Which is Option A and Option E converging on the same visual, with A carrying a gesture E does not.

### 4.2 The one check that gates Option A

**Verify in Blender that the hood's vertex weights are on the `head` bone (and not solely on `neck` or `spine_03`).**

- **If yes → A works, exactly as specified.** Three keys on `head`, done.
- **If no → fall back to E** (lighting only, zero cost) and open a ticket for a blend shape, which is the right long-term answer but carries the #15 landmine.

**This is a ~10 minute check and it is the only unknown standing between the recommendation and a build order.** It is not in my lane (`Art/WIP/GN_Endo_v40.blend` via blend-ai) and I did not run Blender.

---

## 5. ⚠ The same contradiction does **not** touch the face mask — and the interaction is a gift

**Checked as instructed. Result: the face is clean, and the finale's interaction with the emissive-eye chain is a design win.**

### 5.1 The closed mouth is not a problem here

| Question | Answer | Evidence |
|---|---|---|
| Is `antag_face_4k` closed-mouth? | **Yes** | `Content/GN_Character/antag_face_4k.uasset`, 12,448,667 B. Render family `jaw5_closed` / `jaw5_whisper` / `jaw5_open`, 14.09 23:09–23:13 (`AGENTS.md` §3.4) — **closed mouth is the iterated, approved rest pose.** |
| Does the finale need an open mouth? | **No** | GDD §11's only face instruction is «лицо antag крупно» for `CS_MIDPOINT`. **`CS_FINALE` specifies no mouth beat at all** — the finale is a quiet beat. |
| Can the mask open anyway? | **Yes** | `AGENTS.md` §3.2: the mask carries an Armature modifier with `head`/`jaw` vertex groups, and `jaw` is a real bone in the 24. |
| Does the hood-off beat involve the mouth? | **No** | The hood covers the crown and brow. The jaw is below it. |

**So: the cap contradiction and the face-mask state are independent. Nothing about Option A touches the mouth.**

### 5.2 ⭐ The emissive-eye interaction — the reason this ruling is urgent

**The hood is doing shadow work on the emissive eyes, and removing it changes what the eyes mean.**

The eyes are described in `GDD.md:145` as «**белыми глазами без зрачков**» — white eyes, no pupils — and `aaa_detail_execution_plan.md:302` treats the emissive chain as a load-bearing, eyes-gated pass:

> *"does the eyes read as an organic, living glow — soft feathered falloff, faint wet reflection — rather than flat LED or UI rectangles?"*

Levels spec §3.4.4 pins down where the eye chain lands, and it is not the finale:

> *The emissive-eye chain, pixel-verified by another agent, lands in exactly one place in this game: **the peephole**. You do not need a cutscene to see it. **You shine your light through a 1 cm hole at a dark door, and two white eyes without pupils shine back — because the same light that reveals him reveals you.***

**This is the crux, and the cap decision is what makes it a two-beat structure rather than one:**

| Beat | When | Hood | Eyes | Read |
|---|---|---|---|---|
| **1 — the peephole** | `L_HomeDawn`, ~hour 2–3 | **On.** Face in hood shadow. | **Bright relative to a dark door.** Two points in a 1 cm hole. | **Horror.** Stillness, wet skin, closed mouth. Levels spec §3.4.4: *"The horror is the stillness."* |
| **2 — the finale** | `L_HomeDawn`, 6:00 | **Off / back** (Option A). | **Drowned.** The dawn key hits the face directly; the emissive no longer has a dark surround to out-shine. | **Grief.** Two ordinary eyes on a familiar face. |

**`[PROPOSED]`, and I think this is the strongest argument for Option A over every alternative:**

> **Removing the hood is what turns the emissive eyes off.** With the hood on, the eyes are the brightest thing in a shadowed face and they read as *not-human*. With the hood off at 6:00, the dawn is brighter than the emissive, and the same eyes read as *a man's eyes on a metal frame* — which is exactly «на секунду это снова просто старик» (*for a second it is just an old man again*).

**Which means Option A is not a compromise. It is the only option that pays off an entire asset pipeline.** Options B and C leave the hood's shadow in place, so the emissive eyes stay the loudest thing in the frame and the finale is a horror beat wearing a costume. **Option E gets the same lighting effect with no gesture — good, but it is the same *picture*, and the picture is not the whole beat.**

**Therefore, in the lighting design for `CS_FINALE` shot 3:**
- **Dim the eye emissive to its lowest value as the hood comes back.** `[PROPOSED]`, and it should be an explicit Sequencer key on the material parameter, not a lighting accident.
- **Let the dawn key do the work.** The contrast is the point.
- ⚠ **I have not verified the emissive parameter's name or that it is animatable in Sequencer.** `aaa_detail_execution_plan.md` §E describes the pass but the material graph is not in my lane and I have not read it. **`UNVERIFIED` — the executing agent must confirm there is a scalar to drive.**

### 5.3 The dark mouth-interior cavity — checked, and it does not interact

**My brief lists a "dark mouth-interior cavity" that todo #16 owes.** I grepped every `Research/*.md` for `cavity` / `полост` / `mouth interior` / `tongue` and the only hits are **wrinkle-cavity in the texture-baking pipeline** (`aaa_detail_execution_plan.md:228,232,417` — a `Blur sigma 3` luminance cavity feeding a bump map). **There is no documentation of a mouth-interior requirement anywhere in `Research/`.**

**Recording it as `UNVERIFIED` rather than repeating it as fact.** And for the record: **it does not block the finale.** The cap/hood beat does not open the mouth; `CS_MIDPOINT`'s face close-up does not either. **The cavity, if it is a real requirement, blocks the `grandpa_01` «тс-с-с...» jumpscare sting** — which is gameplay, not todo #9. **The finale is safe.**

---

## 6. What this ruling unblocks

| Blocked item | Where | Unblocked by |
|---|---|---|
| `SEQ_CS_FINALE` authoring, **shot 3** (8 s of 90) | `CUTSCENE_SPECS.md` §7.1 | This ruling |
| Levels spec §3.9 `CS_FINALE.1` | `LEVELS_TOWER_HOMEDAWN_SPEC.md:689` | This ruling |
| Levels spec §5 Phase 6.2 gate | `LEVELS_TOWER_HOMEDAWN_SPEC.md:842,854` | This ruling |
| Levels spec §7.1 item 1 | `LEVELS_TOWER_HOMEDAWN_SPEC.md:913` | This ruling |
| `L_HomeDawn` build order, Phase 8.1 | `LEVELS_TOWER_HOMEDAWN_SPEC.md:854` | This ruling |

**Recommended build order while the ruling is pending — this is the point of the recommendation:**

> **Build the other 82 seconds of `CS_FINALE` now.** Shots 1, 2, 4, 5, 6, 7, 8 are independent of this decision — I have verified each. Shot 3 is 8 s of 90 s, and it needs a 3-key `head` animation, not a level, not a cloth sim, and not a re-import. **Chase the ruling in parallel; do not serialise the level behind it.** The levels spec already reached this conclusion at §5 Phase 6.2 and I am agreeing with it rather than re-deciding it.

---

## 7. UNVERIFIED register

| # | Item | Status |
|---|---|---|
| 1 | **The hood's skin weights are on the `head` bone** | **`UNVERIFIED` — the single gate on Option A.** §4.2. ~10 min in Blender. Not run. |
| 2 | Which of the 21 skin groups is the hood | **`UNVERIFIED`.** Not read. |
| 3 | The emissive-eye parameter is a Sequencer-drivable scalar | **`UNVERIFIED`.** §5.2. The pass is described in `aaa_detail_execution_plan.md` §E; the graph was not read. |
| 4 | `GN_Grandpa` is one joined mesh, not separate hood/cloak components | **Inferred from `AGENTS.md` §3.4's «первый join» render family + the 3 material slots + the single 77 MB asset.** Strong, but **not verified in the editor** — I did not launch it. **If the hood turns out to be a separate component, Options A–D all get materially cheaper and Option B stops being expensive.** Worth 2 minutes to confirm. |
| 5 | Chaos Cloth is not built | ✅ **Verified** — `aaa_detail_execution_plan.md:317-336`, `AGENTS.md` §2.5. Todo #15. |
| 6 | `GN_Endo_v40.blend` is the current scene | Per `AGENTS.md` §3.4, 15.09 04:46. Not opened. |
| 7 | A "hoodless variant" mesh would cost a second ~77 MB asset | **Arithmetic, not measurement.** Option B. |
| 8 | The dark mouth-interior cavity | **`UNVERIFIED` — could not find it in any Research doc.** §5.3. Does not block the finale. |
| 9 | **The ruling itself** | **LO. Not mine.** |

---

*End of `CAP_HOOD_RULING.md`. Written 2026-09-25 by Agent 7 (wave 2). `GDD.md` was NOT edited — §4.1 lists the three-line change that would be needed and it is LO's to make. No `Source/`, `Config/`, `Content/`, `Audio/`, or `.uproject` file was touched. No editor, Blender, REAPER, UBT build, llama-server, or ask-eyes was launched.*
