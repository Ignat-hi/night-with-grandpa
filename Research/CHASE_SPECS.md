# CHASE SPECS — `CHASE_1` / `CHASE_2`

> **Todo #9, part 2.** Executable specifications for the two chases of `GDD.md` §12. Written for a gameplay/level agent **who will not read the GDD**.
>
> **Companions:** `BEAT_SHEET.md`, `CUTSCENE_SPECS.md`, `CAP_HOOD_RULING.md`.
>
> **Status: proposal. Nothing here is built. `GDD.md` was not edited.** GDD claims are quoted with line numbers; derivations are `[PROPOSED]`; absences are `NOT IN GDD` or `UNVERIFIED`.

**Author:** Agent 7, wave 2 (2026-09-25).

---

## 0. What the GDD actually says about chases

GDD §12 (`GDD.md:164-168`), verbatim, **in full — this is the entire design record for both chases:**

> ## 12. ПОГОНИ (chase sequences)
>
> - **CHASE_1 (Фаза 1→2)**: подъезд закрыт на замок → 20с погоня через двор к воротам завода: Дед в Charge, стамина-спринт (Shift только в chase), heartbeat-музыка.
> - **CHASE_2 (Фаза 3→4)**: вертикальная погоня по башне: Дед лезет следом по лестнице, Игнат прыгает по настилам, падение = смерть.
> - Стамина связана с дыханием (breath-hold система). Провал погони если Дед потерял (дистанция + время).

**EN gloss:**
- **CHASE_1 (Phase 1→2):** the entrance door is locked → **a 20-second chase** across the yard to the factory gate: Grandpa in **Charge**, **stamina-sprint (Shift only in a chase)**, **heartbeat music**.
- **CHASE_2 (Phase 3→4):** a **vertical** chase up the tower: Grandpa **climbs the ladder after you**, Ignat **jumps across the decking**, **a fall = death**.
- **Stamina is tied to the breath-hold system.** The chase fails if Grandpa loses you (**distance + time**).

**And GDD §2.2 (`GDD.md:40`) on what running costs:**
> **RU:** Бег (Shift) — на 120 м, почти самоубийство.
> **EN:** Run (Shift) — audible at **120 m**, almost suicide.

**GDD §2.4 (`GDD.md:42`) on the breath-hold the stamina is tied to:**
> **RU:** В укрытии дыхание Игната слышно Деду, если тот в 3 м — зажми «задержать дыхание» (пробел), шкала воздуха.
> **EN:** In cover, Ignat's breathing is audible to Grandpa if he is within 3 m — hold "hold your breath" (**Space**), an air meter.

**What is hard design and what is not, in four lines of prose:**

| From the GDD | Verdict |
|---|---|
| **"20с погоня"** — 20 seconds | ✅ **A real, usable number.** The only hard duration in either chase. |
| **"Shift только в chase"** — Shift only in a chase | ✅ **A real scope constraint**, and it resolves a code comment (§5). |
| **"Падение = смерть"** — a fall is death | ✅ **A real rule.** Cheap to build, expensive to balance. |
| **"дистанция + время"** — distance + time | ⚠ **A shape, not a spec.** Which distance, over how much time — unstated, and it collides with the antagonist's senses (§6). |

---

## 1. Which chase is where — and a correction to the brief's premise

**The brief asked "which of the two chases is post-tower, and in which level". Neither is post-tower. Both answers are in the GDD's own labels.**

| | GDD label | Actual location | Level asset | Exists? |
|---|---|---|---|---|
| **`CHASE_1`** | «Фаза 1→2» | The **courtyard**, from the locked entrance door to the factory gate | `L_ParkNight` (out), handoff to `L_FactoryNight` | ✅ both exist |
| **`CHASE_2`** | «Фаза 3→4» | **Inside** the water tower, from Z3 upward | `L_TowerNight` | ❌ **does not exist** |

**`CHASE_2` is the tower chase, and it happens *during* Phase 3, not after it.** Levels spec §2.9 places it precisely: **fires on reaching Z3**, the crossroads, «*which is exactly where the two-route decision makes a committed run necessary*». The GDD's «Фаза 3→4» means "on the road from Phase 3 to Phase 4" — and the tower *is* that road (`GDD.md:152`, the window into the drying shop). **No chase occurs in Phase 4 / `L_HomeDawn` at all** — levels spec §3.7.3 is explicit: sprint **disabled** there, «*There is no chase in the finale — it is a hold.*» **That is correct and it should stay: sprinting in a 72 m² flat would be both a design error and a cruel one.**

**One unresolved reading, flagged not resolved:** GDD labels `CHASE_2` «Фаза 3→4», which could also be read as firing at the *handoff* — i.e. after Ignat is through the window. Levels spec §2.9 reads it as mid-tower. **I adopt the mid-tower reading** (a 21 m ascent is the chase; the window is the reward) and note the alternative.

---

## 2. The stamina model

### 2.1 What the C++ lane has actually landed

**Cross-checked against `Source/GrandpaNight/Character/GNCharacter.h` as of 2026-09-25 22:05.** Note: **this file was being edited while I read it** — it went 136 → 173 → 210 lines across three of my reads this session. Everything below is quoted from the 210-line state.

```cpp
// GNCharacter.h:156-158
/** [PROPOSED] ~1.67x WalkSpeed. A kid sprinting for six seconds. */
UPROPERTY(EditAnywhere, Category = "Grandpa|Sprint")
float SprintSpeed = 400.0f;

// GNCharacter.h:160-162
/** [PROPOSED] Seconds of continuous sprint the pool holds. */
float SprintStaminaPool = 6.0f;

// GNCharacter.h:164-167
/** [PROPOSED] Seconds of not-sprinting to refill the pool. Twice the pool
 *  on purpose, so a panicked sprint costs more than a clean one. */
float SprintStaminaRecovery = 12.0f;

// GNCharacter.h:169-172
/** GDD §2.2: "Дед слышит на 40 м. Бег (Shift) — на 120 м, почти самоубийство."
 *  120/40 = 3.0, so sprinting triples the emitted footstep loudness. */
float SprintNoiseLoudnessMultiplier = 3.0f;
```

The lane's own header comment (`GNCharacter.h:150-153`) is honest and correct about its own status:

> *Every number here is `[PROPOSED]` unless the comment says otherwise: GDD §12 names the sprint and its chase-only scope but gives no speeds, no pool size and no recovery rate. **The 3.0 noise multiplier is the one value the GDD does pin down**, via §2.2's 40 m / 120 m.*

**That is exactly right, and I want to say so plainly: the C++ lane is the best-documented code in this project.** Every value is marked `[PROPOSED]` at the declaration, with the GDD citation where one exists. Nothing is fabricated and nothing is silent.

### 2.2 Cross-check against the level spec

| Parameter | C++ lane (`GNCharacter.h`) | Levels spec §2.7.4 | Verdict |
|---|---|---|---|
| Sprint pool | `SprintStaminaPool = 6.0f` s | **6.0 s** | ✅ **AGREE, exactly** |
| Recovery | `SprintStaminaRecovery = 12.0f` s | **12.0 s** | ✅ **AGREE, exactly** |
| Sprint speed | `SprintSpeed = 400.0f` cm/s | not specified | ✅ **1.67× walk (240).** Sensible for an 11-year-old; UE's CMC default sprint is 600, so 400 is a deliberate, conservative choice. |
| Noise multiplier | `SprintNoiseLoudnessMultiplier = 3.0f` | not specified | ✅ **Correctly derived from `GDD.md:40` (120/40 = 3.0).** ⚠ **But see §3 — the arithmetic has a consequence the comment does not mention.** |
| **Ladder-climb pool** | **MISSING** | **3.0 s** before a forced hang | ⚠ **CONFLICT — see §4.2** |
| Breath-hold tie | **MISSING** | 5.0 s max, 8.0 s recovery | ⚠ **CONFLICT — see §4.3** |
| Jump | **MISSING** | gaps ≤ 2.2 m, one per route over standing range | 🔴 **BLOCKER — see §4.1** |
| Fall = death | **MISSING** | any drop > 1.5 m | 🔴 **BLOCKER — see §4.1** |

**No silent divergence. I could not find a single number where the C++ lane and the level spec disagree — they agree on both shared values to the decimal.** Everything flagged below is a **gap**, not a contradiction. That is a good outcome and I am reporting it as such.

### 2.3 The stamina model, complete

**Model, as the code implies it `[PROPOSED]` — the code does not yet state the recovery curve, so I am assuming linear and flagging it:**

| Quantity | Value | Source |
|---|---|---|
| Pool | **6.0 s** of continuous sprint | `GNCharacter.h:162` |
| Recovery | **12.0 s standing still to refill from zero** | `GNCharacter.h:167` |
| Recovery rate | **0.5 /s** (linear) `[PROPOSED]` — **unverified; the header says "refill the pool" without specifying the curve** | derived |
| Sprint speed | **400 cm/s** | `GNCharacter.h:158` |
| Walk speed | **240 cm/s** | `GNCharacter.cpp:43` |
| Crouch speed | **110 cm/s** | `GNCharacter.cpp:44` |
| Sprint distance on a full pool | **24.0 m** | `6.0 × 400` |
| Walk distance in a recovery window | **28.8 m** | `12.0 × 240` |
| Exposed-noise multiplier while sprinting | **×3.0** → `FootstepNoiseLoudness` 0.55 → **1.65** | `GNCharacter.h:172`, `GNCharacter.h:201` |

### 2.4 ⭐ The number the level designer actually needs

**Over a 20-second chase, starting with a full pool, the player can sprint for exactly 8.0 seconds and must walk for 12.0:**

```
t =  0.0 –  6.0 s   sprint   (pool 6.0 → 0.0)      6.0 s sprint
t =  6.0 – 18.0 s   walk     (pool 0.0 → 6.0)     12.0 s walk
t = 18.0 – 20.0 s   sprint   (pool 6.0 → 4.0)      2.0 s sprint
                                    total          8.0 s sprint / 12.0 s walk
```

**Ground covered ≈ 32.0 m sprinting + 28.8 m walking ≈ 60.8 m.**

**`CHASE_1`'s run must therefore be ~60 m of path**, and it is a **run-and-walk**, not a hold-Shift. That is a better chase than a hold-Shift: the 12-second forced walk is the tension, and the second 2-second sprint at t=18 is the panic button. `[PROPOSED]` — but it falls out of the C++ lane's own two numbers, and **it is the kind of thing a level designer has to know before blocking the courtyard, not after.**

⚠ **Sanity check against the level:** `L_ParkNight` is **120 m × 120 m, flat, zero verticality, ~30 hand-built actors** (per my brief, from another agent's verification; `rt_evidence.md` §7's "template placeholder" claim about the world origin is **wrong** and I am not relying on it). **60 m fits three times over.** No constraint.

---

## 3. ⚠ The noise multiplier has a consequence the code comment does not mention

`SprintNoiseLoudnessMultiplier = 3.0f` × `FootstepNoiseLoudness = 0.55f` (`GNCharacter.h:201`) = **1.65**.

And in `GNThreat.h`:

| Constant | Value | Line | Meaning |
|---|---|---|---|
| `StalkHearingThreshold` | **0.3** | `GNThreat.h:45` | *How loud a footstep must register before Grandpa starts stalking.* |
| `ChargeHearingThreshold` | **0.75** | `GNThreat.h:58` | *If Grandpa hears a strong noise event, he runs at it.* |

**1.65 > 0.75. Every single sprint step is, by the code's own thresholds, a Charge trigger.**

**Is that intended?** It is *arguably* exactly right — `GDD.md:40` calls running «**почти самоубийство**» (*almost suicide*), and a chase you can start and stop at will is not a chase. **But it is currently an accident of arithmetic rather than a decision**, and it is the difference between two completely different sequences:

| If sprint always aggros | If sprint is loud but avoidable |
|---|---|
| The chase is **unbreakable by silence.** You cannot create distance by standing still. | The chase is a **conversation**: sprint to open a gap, walk to close his attention, sprint again. |
| The only break is **geometry** — a wall, a deck, a closed door. | The break is a **skill test** the player can repeat. |
| The GDD's «Дед потерял (дистанция + время)» must be a **sight** test. | The GDD's break condition works as written. |

**Recommendation to the C++ lane: state the intent in the comment, one line, and verify it in PIE.** Either is defensible. What is not defensible is shipping a design that emerged from `0.55 × 3.0 > 0.75` without anyone having decided it.

⚠ **And I cannot verify the underlying model.** The lane's comment says sprinting is *triple the loudness* to match the GDD's *triple the distance*. **Whether a 3× loudness equals a 3× audible distance depends on how `GNThreat`'s hearing config decays loudness with distance, and I have not read that config.** Marking `UNVERIFIED`. **The honest resolution is a PIE measurement — sprint at 40 m, 80 m, 120 m, and record when he transitions — not an argument about the math.**

---

## 4. Conflicts, gaps, and blockers

### 4.1 🔴 BLOCKER — `CHASE_2`'s jump is impossible, and the level is designed around it

**GDD §12 (`GDD.md:167`), verbatim:**
> **RU:** Игнат **прыгает по настилам**, падение = смерть.
> **EN:** Ignat **jumps across the decking**, a fall = death.

**The player character cannot jump.** Three properties in `GNCharacter.cpp`, all set in the constructor:

| Line | Code | Effect |
|---|---|---|
| **`:46`** | `GetCharacterMovement()->JumpZVelocity = 0.0f;` | **Jump velocity is zero. Ignat cannot leave the ground.** |
| **`:47`** | `GetCharacterMovement()->AirControl = 0.0f;` | **Even if he could jump, he could not steer in the air.** The 2.2 m gaps are described as aimed jumps across decking; a fixed-velocity arc with zero air control cannot be aimed. |
| **`:45`** | `GetCharacterMovement()->bCanWalkOffLedges = false;` | He cannot step off a ledge either. Falling is only reachable by walking off a genuinely open edge. |

**And the level is already sized for a jump that does not exist.** Levels spec §2.7.4 (`LEVELS_TOWER_HOMEDAWN_SPEC.md:400`), verbatim:

> *GDD §12 has Ignat «прыгает по настилам» — jumping across decking. Spec the gaps at **≤ 2.2 m** so a jump is a real but not desperate act, and make **one** gap per route exceed standing jump range so the player must find a ladder.*

**A 2.2 m gap with `JumpZVelocity = 0` is not a jump, it is a wall.** And levels spec §2.3.2 makes deck edges a `NavArea_Null` / 45 cm navmesh inset, so a player who reaches a gap simply **stops**. **Every gap in the tower becomes a soft-lock, not an obstacle.**

**This is the hardest blocker in todo #9 part 2 and it is on nobody's list.** Neither the level spec nor the C++ lane's chase work addresses it. It is not a tuning problem: **three movement properties and a `KillZ` are required, and none of them exist.**

**What it needs `[PROPOSED]`** — not my lane, stating it so it gets owned:

1. **`JumpZVelocity` → a value that clears 2.2 m for an 11-year-old at 400 cm/s sprint.** `[PROPOSED]` ≈ 420–460 cm/s. Sanity: apex `= v²/(2g)`; at 440, `= 193600/1962` ≈ **0.99 m**, air time `2v/g` ≈ **0.9 s**, at 400 cm/s that is **~36 cm of horizontal reach in a standing jump** and far more at a sprint. ⚠ **I am not going to put a final number here** — a jump arc is one of the few things in this project that genuinely must be tuned in PIE, not on paper. **I am flagging that 0.0 is wrong and the target is "a 2.2 m gap is a real but not desperate act".**
2. **`AirControl` → non-zero**, or the jumps are unaimable. `[PROPOSED]` 0.3–0.5, to be tuned.
3. **A per-deck `KillZ` or a fall-height check at the 1.5 m line** (levels spec §2.7.4: *«**No fall-damage curve.** A 1.5 m tolerance lets a player survive a stair misstep without softening a real fall to anything survivable.»*).
4. ⚠ **And `bCanWalkOffLedges = false` needs a decision**, not a default: levels spec §2.8 says it is "on **Grandpa only**" (`GNThreat.cpp:34`) — but `GNCharacter.cpp:45` sets it on **the player too**. **Levels spec's Tower navmesh rationale ("`bCanWalkOffLedges=false` is on Grandpa only; the player has no such guard, so the navmesh is the safety rail") is therefore factually wrong about the player.** In a game about falling to your death, the player having a ledge guard is a design decision, and the level spec reasoned around it without noticing. **Flag to whoever owns the level spec — I am not editing their file.**

### 4.2 ⚠ CONFLICT — one stamina pool for a sprint and a climb

GDD §12 `CHASE_2` is «**вертикальная** погоня» — a *vertical* chase. Levels spec §2.7.4 therefore **splits the pool**:

| | Value | Levels spec's reasoning |
|---|---|---|
| Sprint | **6.0 s** | 6 s ≈ one deck ring (~30 m) |
| **Ladder climb** | **3.0 s** before a forced hang | 3.0 s ≈ 4.5 m of climb at 1.5 m/s — **i.e. one ladder. You can clear exactly one deck per breath.** |
| Recovery | 12.0 s | 2× the sprint pool, so a mistake costs more than a correct move |

**The C++ header has one pool (`SprintStaminaPool = 6.0f`) and no ladder concept.** With a 6-second pool on every ladder, the climb is free and `CHASE_2` stops being a climb and becomes a sprint up a stairwell — **a different sequence, and a much worse one**, because the tower's whole point per `GDD.md:152` is *«чем выше Игнат, тем тише он для Деда, но металл выдаёт скрипом»* — the tension is that you are spending a resource to move vertically.

**`[PROPOSED]`, and it is the C++ lane's call, not mine:** either add a second `StaminaLadderPool = 3.0f` consumed by `MOVE_Custom` on a `LadderVolume`, or accept 6 s and accept that the tower's ladders are not a resource. **Flag it rather than resolving it** — the lane owns the numbers and the comment block shows they know what they are doing.

### 4.3 ⚠ CONFLICT — the GDD says stamina *is* the breath meter; the code has stamina alone

GDD §12, verbatim: «**Стамина связана с дыханием (breath-hold система).**» / *"Stamina is tied to the breath-hold system."*

**This is one sentence and it couples two mechanics.** It says the pool you spend on sprinting is the *same* air you hold when hiding, and GDD §2.4 (`GDD.md:42`) is the other half: *«в укрытии… если тот в 3 м — зажми "задержать дыхание" (пробел), шкала воздуха»*.

**Neither exists in the C++ header.** There is no breath-hold, no air meter, no Space binding, and no E (hide) binding. The chase-sprint work added `SprintAction` (Shift) only.

**Why the coupling matters more than it looks:** a **shared** pool is a genuinely good design — it is the reason breath-hold is frightening in the first place, and it means the player cannot both flee and hold still. A **separate** pool is simpler and is what the C++ lane has effectively built. **The GDD says shared. I am flagging the gap, not overriding the GDD.**

⚠ **Consequence if shared, which the level spec already half-anticipates:** the Home's 8-minute door hold needs a breath meter (levels spec §3.7.3 ties the 3 m hold distance to breath-hold), and the tower's only hiding spot is the Z5 tank interior (levels spec §2.7.4). **One pool across all three would mean the 3 m stealth rule and the 6 s sprint are the same decision.** That is good design and it is a lot of tuning.

### 4.4 ⚠ The break condition is in tension with the antagonist's own senses

GDD §12, verbatim: «**Провал погони если Дед потерял (дистанция + время).**» / *"The chase fails if Grandpa loses you (distance + time)."*

Levels spec §2.7.4: **lose line-of-sight ≥ 4.0 s AND ≥ 15 m vertical.**

**The GDD's antagonist cannot do either half of that.**

| The rule | The counter-rule, from the same GDD |
|---|---|
| He loses you at 15 m. | **He hears a sprint at 120 m** (`GDD.md:40`) and **a walk at 40 m** (`GDD.md:40`). 15 m is *inside his walking hearing range.* Distance cannot break it. |
| He loses line-of-sight. | **«Зрение почти отсутствует: старческая катаракта в обеих глазах, белый туман»** (`GDD.md:24`) — *vision almost absent: senile cataract in both eyes, white fog.* **A nearly blind man does not "lose line of sight" in a meaningful sense.** The beam test in `GNThreat.cpp:279-281` is the one place geometry stops mattering, and per levels spec BUG-T1 it is currently a **2D** test. |

**And if the sprint-noise arithmetic in §3 is right (1.65 > `ChargeHearingThreshold` 0.75), then sprinting never stops aggroing at all** and the break cannot be acoustic under any reading.

**`[PROPOSED]` resolution — and this is my one real design contribution to todo #9, so I want to be explicit that it is a proposal:**

> **The break must be *geometry*, not perception.** The player breaks the chase by putting a **solid surface between them and him**, not by getting quiet or getting far. On the tower that is **the metal deck itself** — `GDD.md:152`, «его шаги отзываются в железных настилах» (*his steps answer through the iron decking*) — and levels spec §2.8 already makes Grandpa's 192 cm capsule unable to fit the 1.2 m deck-to-deck service gaps that a 120 cm navmesh agent fits through. **The architecture is already the break condition. The design is already built; it just is not written down as one.**

**This is the only break that survives both constraints simultaneously**, it needs no vision model, and it is consistent with `GDD.md:152` rather than invented beside it.

**Consequence for `CHASE_1`:** there is no metal deck in the courtyard. **So `CHASE_1`'s break must be the factory gate — a door that closes.** GDD §12 puts the gate at the *end* of the run («20с погоня через двор **к воротам завода**» — *across the yard to the factory gates*), which is already a geometry break. **The 20 seconds is the approach, the gate is the break, and the game does not say what happens if he reaches you first — because death is the answer (`GDD.md:45`).** Clean. No change needed to the GDD, only the sentence written down.

### 4.5 The heartbeat music does not exist and cannot ship

GDD §12 `CHASE_1`, verbatim: «**heartbeat-музыка**».

**Two separate problems, both hard:**

1. **It is not a recording.** A heartbeat is a synthesis problem, not a sourcing problem — a two-thump low sine with a pitch envelope, which is what a MetaSound synth graph is for. **Zero MetaSound assets exist in `Content/`.**
2. **Even a sourced heartbeat could not ship.** `AUDIO_SOURCES.md` lines 35-41: of 51 inventoried audio files, the 44 `YES` are **all voice WAVs**. The 4 music tracks are `NO` (commercial album) and the 3 rain FLACs are `REPLACE`. **There is no licence-clear music of any kind in the project.** `AUDIO_SOURCES.md:66` names the compliant route: *"commission-free procedural/drone score … or use a public-domain recording (IMSLP / Musopen / Openair)"*, and `AGENTS.md` §5 forbids purchases.

**`[PROPOSED]`: a heartbeat is the *right* thing to synthesise rather than sample, precisely because a sample would hit the licence wall and a synth does not.** It is also the only music in the game that is diegetic-adjacent rather than a score, and it can be driven by the same `[PROPOSED]` stamina value the HUD reads. **But it needs a MetaSound graph, and there is none.**

---

## 5. Sprint and `GNCharacter.cpp:42` — the code comment is not gospel, and here is why

**The comment, verbatim (`GNCharacter.cpp:42`):**
```cpp
// Soft kid walk speed. Sprint is not part of this game's vocabulary.
GetCharacterMovement()->MaxWalkSpeed = 240.0f;
```

**GDD §12, verbatim (`GDD.md:166`):**
> **RU:** …Дед в Charge, **стамина-спринт (Shift только в chase)**, heartbeat-музыка.
> **EN:** …Grandpa in Charge, **stamina-sprint (Shift only in a chase)**, heartbeat music.

**And GDD §2.2 (`GDD.md:40`), the sprint's hearing cost:**
> **RU:** …Бег (Shift) — на 120 м, почти самоубийство.
> **EN:** …Run (Shift) — audible at 120 m, almost suicide.

**The code comment is superseded by the GDD, not contradicted by it.** Both §2.2 and §12 name Shift and name a cost; the comment describes the *base loop* — `GDD.md:37`, «СЛУШАЙ → ОЦЕНИ → ДВИГАЙСЯ/ЗАМРИ → ОБОРОНЯЙСЯ» — which genuinely has no place to put a sprint. **The comment was never wrong. It was scoped.**

**The C++ lane reached this reading independently and wrote it down** (`GNCharacter.h:69-77`), which I am quoting rather than paraphrasing because it is the correct reconciliation and it should not be re-derived:

> *Sprint is deliberately NOT part of the base loop. The constructor comment in the .cpp ("Sprint is not part of this game's vocabulary") is the rule for the СЛУШАЙ → ДВИГАЙСЯ → ОБОРОНЯЙСЯ cycle. GDD §12 carves out exactly one exception — "стамина-спринт (Shift только в chase)" — and §2.2 keys it to Shift. The gate is one boolean, `bChaseActive`, evaluated in a single place in Tick. **Do not add a second path to sprint.***

**Adopted. This also has a UI consequence nobody has written down: `SetChaseActive(bool)` is a `BlueprintCallable` the *level* calls** (`GNCharacter.h:90-94`, «*Caller: the chase trigger in the level*»), so **the chase-open trigger is level content, not code.** Both triggers — CHASE_1 at the locked door, CHASE_2 at the tower's Z3 — are volumes or blueprints that must be placed. That is a level dependency, and it is in §6.

---

## 6. `CHASE_1` — Phase 1→2, the courtyard

**Level: `L_ParkNight` (103,678 B, exists) → handoff to `L_FactoryNight` (75,180 B, exists).** GDD §12 gives no level; the beats are the courtyard and the factory gate, so this is not an inference.

**Duration: 20 seconds. This is the GDD's own number** (`GDD.md:166`, «20с погоня») and the only hard duration in either chase. **Hold the player to it.** A chase that can be outlasted by hiding in a bush for 40 s is not a chase.

### 6.1 Phase table

| Phase | Trigger | Level / zone | Player objective | Grandfather behaviour | Stamina drain / recovery | Duration | Fail state | Escape condition |
|---|---|---|---|---|---|---|---|---|
| **C1.0 — the lock** | Player reaches the entrance door and it **will not open** | `L_ParkNight`, courtyard, at the entrance | Learn it is locked. Turn around. | **Not yet present.** He is still on his round. | **None. Sprint is refused** — `SetChaseActive` has not fired, and `GNCharacter.h:90-92` is explicit: *«Sprint is refused outright while false.»* | ~4 s `[PROPOSED]` | n/a — the lock cannot kill | n/a |
| **C1.1 — the open** | `SetChaseActive(true)` fires | Same | **Run for the gate** | **Charge**, committed. He was already coming | Pool 6.0 → 0.0 | **6.0 s** | Caught → `AttackDistance = 220` cm (`GNThreat.h:62`) → jumpscare (`GDD.md:45`) | — |
| **C1.2 — the forced walk** | Pool empty | Same, ~30 m from the gate | **Run out of breath.** Walk, listen, use cover | Charge, closing | **Recovery 0 → 6.0** | **12.0 s** | Caught → death | — |
| **C1.3 — the last sprint** | Pool refilled at t = 18.0 s | The factory gate | **2 seconds.** Enough or not enough | Charge, closing | Pool 6.0 → 4.0 | **2.0 s** | Caught in the last 2 s → death | **The gate.** |
| **C1.4 — the gate** | Player crosses | `L_FactoryNight` | **Phase 2 begins** | He stops at the gate `[PROPOSED]` | Pool 4.0, refills to 6.0 by t = 26 s | ~2 s | — | **Level-load boundary** |

**Total 20.0 s of chase + ~6 s of bookends. 8.0 s of sprint, 12.0 s of forced walk. ≈ 60.8 m of ground** (§2.4).

### 6.2 What must exist before `CHASE_1` can be built

| # | Dependency | Exists? | Note |
|---|---|---|---|
| 1 | `SetChaseActive` implementation | ⚠ **header only** | `GNCharacter.h:93-94` declares it. **No definition in the `.cpp` — the `.cpp` is dated 13.09 and untouched.** See §7. |
| 2 | `SetSprintHeld` + `HandleSprintStart` / `HandleSprintEnd` | ⚠ **header only** | `GNCharacter.h:98-99`, `:181-182`. Same. |
| 3 | A **Shift binding** | ⚠ **header only** | `SprintAction` (`GNCharacter.h:53-54`) is declared. `GNCharacter.cpp`'s runtime IMC bootstrap (`:58-90`) maps WASD/arrows/F/Ctrl/C and **not Shift** — so the binding is a C++ change, not an asset. The lane's own comment (`GNCharacter.h:96-97`) says it will bind Shift at runtime «*Until then*». |
| 4 | **A chase trigger volume / BP calling `SetChaseActive(true)`** | ❌ | **Level content. `GNCharacter.h:90-92`: «*Caller: the chase trigger in the level.*»** This is the single most-missed dependency: the C++ is useless without a placed trigger. |
| 5 | A **lockable entrance door** in `L_ParkNight` | ❌ | GDD §12: «подъезд закрыт на замок». `Steel, door, mortice lock, worn` — levels spec §3.2 H1, rated **Must**, **un-sourced** (megascans §11). |
| 6 | A **courtyard path ~60 m** to a factory gate | ❌ | `L_ParkNight` is 120 × 120 m flat with ~30 actors, so the *ground* exists. **The 60 m of designed path with cover does not.** Levels spec §5 Phase 0.1's placeholder audit applies — **the world-origin sector is template leftovers, so the real park's geography has never been surveyed** (levels spec §7.2 item 9). **Read the map before blocking the run.** |
| 7 | `GN_Grandpa_Anim_GN_Endo_GN_Charge` | ✅ **exists** (58,788 B) | GDD §12: «Дед в Charge». ⚠ **Never verified playing in PIE** — `AGENTS.md` §4 priority 1 item 1: reproduction in PIE is *not documented*. |
| 8 | A **stamina HUD bar** | ❌ | `GetStaminaNormalized()` (`GNCharacter.h:87-88`) is the data source. **Zero UMG widgets in `Content/`.** GDD §7 item 6 lists «UI: часы ночи, шкала дыхания, батарея фонаря» — all absent. |
| 9 | Heartbeat | ❌ **LICENCE + no MetaSound** | §4.5. |
| 10 | Footstep SFX at a sprint cadence | ❌ | `OnFootstepTaken(bool bCrouched)` (`GNCharacter.h:120-121`) is the hook. **All 25 footstep groups missing** (`GDD.md:124`). |
| 11 | `AttackDistance` retuned for a chase | ⚠ | `220.0f` (`GNThreat.h:62`) is a 2.2 m catch radius — **appropriate for a 2-metre-radius kill and probably too generous for a sprinting boy.** `[PROPOSED]` tighten for the chase. **Not verified in PIE** (levels spec §7.3 item 16). |

---

## 7. `CHASE_2` — Phase 3, the water tower

**Level: `L_TowerNight` — ⚠ DOES NOT EXIST** (levels spec §1.1). **Nothing in this chase can be built until the tower exists, and the tower is itself a multi-session build** (levels spec §5 Phases 0–7).

**Duration: `NOT IN GDD`.** GDD §12 gives no number for `CHASE_2` — it gives 20 s for `CHASE_1` and nothing here. Levels spec §2.7.4 estimates **45–70 s of continuous climbing** for a 21 m tower with 6 ladder transitions. `[PROPOSED]` **60 s**, and I would rather be visibly wrong at 60 s than quietly assert a number the GDD does not contain.

### 7.1 Phase table

| Phase | Trigger | Level / zone | Player objective | Grandfather behaviour | Stamina drain / recovery | Duration | Fail state | Escape condition |
|---|---|---|---|---|---|---|---|---|
| **C2.0 — the crossroads** | Reaching **Z3** | `L_TowerNight`, Z3 | **Pick a route and commit** | **He enters the shaft below** | `SetChaseActive(true)` fires | ~3 s | n/a | n/a |
| **C2.1 — the first ladder** | Route chosen | Z3 → Z4 | **Climb.** One deck per breath | **Climbing after you, on the ladders** | **[PROPOSED] 3.0 s ladder pool** — ⚠ **not in the C++ header, see §4.2** | ~8 s | Caught on a ladder → death | — |
| **C2.2 — the jump** | Gap in the decking | Z4, Z5 | **Jump ≤ 2.2 m.** One gap per route exceeds standing range — find a ladder | Below, on the deck under you | Sprint pool 6.0 if he is close | ~10 s | **Any drop > 1.5 m = death** | — |
| **C2.3 — the deck** | Z5 tank interior | Z5 | **Hide. Hold your breath** — he is below and the metal carries | **Under the tank, listening** | **Breath-hold 5.0 s max, 8.0 s recovery** — ⚠ **not in the C++ header, see §4.3** | ~10 s | He reaches the Z5 deck → death | — |
| **C2.4 — the ascent** | Z6 | Z6 → Z7 | **Last climb.** Everything you have left | Climbing, closer | Whatever is left of both pools | ~14 s | Caught → death | — |
| **C2.5 — the window** | Z7 | Z7, the drying-shop window | **Through the window. Phase 3 won.** | **Cannot follow — 192 cm capsule, 1.2 m gaps** (levels spec §2.8) | Refills | ~5 s | Reaching the window is the win | **Architecture. There is no other answer.** |

**≈ 50–60 s. `[PROPOSED]`.**

### 7.2 The escape condition is architectural, and that is the design

**GDD §9 (`GDD.md:152`), verbatim:**
> **RU:** Дед-эндоскелет ходит ВНИЗУ — его шаги отзываются в железных настилах… **Цель: пролезть в окно сушильного цеха.**
> **EN:** The endoskeleton walks BELOW — his steps answer in the iron decking… **Goal: get through the drying-shop window.**

Levels spec §2.8, verbatim, and this is the single cheapest decision in the whole tower:
> *Grandpa's 192 cm capsule will **not** fit through [the 1.2 m deck-to-deck service gaps] — which is a **free, verified, architecture-enforced** expression of "he cannot follow you up there."*

**So `CHASE_2`'s escape is not a stealth check. It is a capsule radius.** And **GDD §12's «Дед лезет следом по лестнице»** (he climbs the ladder after you) is in direct tension with it — if he climbs, he can follow. **Reconciliation `[PROPOSED]`, and it is the only one that works:** he climbs the **ladders** but cannot fit the **gaps**, so he is always one deck behind and arrives at each level *after* you have crossed the next gap. **The chase is a permanent one-deck lag.** That is scarier than a gap you can be caught in, and it needs no new code — it is what the navmesh already does.

⚠ **And this makes the break condition of §4.4 concrete: you do not out-wait him, you out-climb him.**

### 7.3 What must exist before `CHASE_2` can be built

| # | Dependency | Exists? | Note |
|---|---|---|---|
| 1 | **`L_TowerNight.umap`** | ❌ **BLOCKING** | Does not exist. Multi-session build (levels spec §5). |
| 2 | **`JumpZVelocity` / `AirControl` / `KillZ`** | ❌ **BLOCKING** | §4.1. **Three movement properties and a fall check. The 2.2 m gaps are unwalkable and uncrossable today.** |
| 3 | A **chase trigger at Z3** | ❌ | `SetChaseActive(true)`. Level content. |
| 4 | **Ladder traversal** | ❌ | Levels spec §2.3.2: `MOVE_Custom` on a `LadderVolume`. §7.3 item 19: *«Ladder traversal is unproven… never built in this project.»* |
| 5 | **Grandpa's vertical pursuit** | ❌ **BLOCKING, and big** | Levels spec §4.5: his only movement primitive is `MoveToLocation`. **He must climb navmesh-free** — a new state or a `bClimbMode` flag. *«CHASE_2 is the only place Grandpa moves vertically, and it must not go through Recast.»* |
| 6 | **Per-deck footstep surfaces (3+ variants)** | ❌ | `GDD.md:152`: the deck is the information channel. Levels spec §2.7.3. |
| 7 | A **`MetalRattle` layer driven by vertical distance** | ❌ | Levels spec §2.7.3. *«Do not reuse `EGNProximity` for it — the enum (`GNGameTypes.h:28-33`) has exactly 3 values and is the wrong shape.»* |
| 8 | **BUG-T1** — the 2D flashlight beam test | 🔴 **BLOCKING** | Levels spec §4.4: `GetSafeNormal2D()` ×2 at `GNThreat.cpp:279-281` plus `FlashlightLethalRange = 900` (`.h:66`) at `:287`. **During a vertical chase, standing on the deck above him with the flashlight on is an instant scripted kill.** ⚠ **Partially addressed** — `FlashlightVerticalLethalRange` (`GNThreat.h:76-83`) now exists, so the lane is on it. **The 2D→3D swap is the open half.** |
| 9 | `CloseProximityDistance` 1200 / `NearProximityDistance` 3600 | ⚠ **wrong for a tower** | Levels spec §2.7.2 recommends 900/2700. On a 4.2 m deck pitch, 1200 cm means *you are always in `Close`.* |
| 10 | A **stamina + breath HUD** | ❌ | Same as `CHASE_1` #8. |
| 11 | A **jump/land audio beat** | ❌ | No footsteps, no SFX at all. |

---

## 8. 🔴 The single most urgent cross-lane finding

**`GNCharacter.h` does not currently compile, and it is being edited right now.**

I read the file three times during this session and it grew **136 → 173 → 210 lines**, last written **2026-09-25 22:05:37**. The `.cpp` beside it is **7,488 bytes, dated 2026-09-13** — untouched.

**The header declares an API whose implementation and state do not exist:**

| Declared | Line | Its problem |
|---|---|---|
| `bool IsChaseSprintActive() const { return bSprintActive; }` | `GNCharacter.h:81` | **`bSprintActive` is not declared anywhere in the project.** Grepped all of `Source/`. |
| `bool IsChaseActive() const { return bChaseActive; }` | `GNCharacter.h:84` | **`bChaseActive` is not declared anywhere in the project.** |
| `float GetStaminaNormalized() const;` | `GNCharacter.h:88` | Declared, **no definition**, and **no stamina member exists to return.** |
| `void SetChaseActive(bool bActive);` | `GNCharacter.h:94` | Declared, **no definition.** |
| `void SetSprintHeld(bool bHeld);` | `GNCharacter.h:99` | Declared, **no definition.** |
| `void HandleSprintStart(); HandleSprintEnd();` | `GNCharacter.h:181-182` | Declared, **no definitions.** |

**The private state block (`:189-209`) contains only** `bFlashlightOn`, `bListening`, `bDead`, `FootstepIntervalDistance`, `FootstepNoiseLoudness`, `CrouchedNoiseMultiplier`, `LastFootstepLocation` — **plus the four `Sprint*` tuning floats, which are not the state.** The two booleans and the stamina accumulator are simply not written yet.

**The two inline `BlueprintPure` getters will fail to compile** — inline functions referencing undeclared members are hard errors, not link errors. **And `GNCharacter.h:74-76` states the design intent as a fact** (*"The gate is one boolean, `bChaseActive`, evaluated in a single place in Tick"*) which is not yet true.

**I am not touching `Source/` — it is not my lane and the lane that owns it is mid-edit.** But: **until that lands, `GNCharacter.h` breaks every build, which blocks the level lane, the editor lane, and the PIE smoke tests everything else depends on.** The four `Sprint*` values are correct and well-documented; **they just need their state variables and their `.cpp`.**

---

## 9. UNVERIFIED / NOT IN GDD register for chases

| # | Item | Status |
|---|---|---|
| 1 | `CHASE_2` duration | **`NOT IN GDD`.** GDD §12 gives 20 s for `CHASE_1` and **nothing** for `CHASE_2`. `[PROPOSED]` 50–60 s from levels spec's 45–70 s climb estimate. |
| 2 | `CHASE_1` duration | ✅ **GIVEN — 20 s** (`GDD.md:166`). The one hard number. |
| 3 | Sprint speed, pool size, recovery rate | `NOT IN GDD`. C++ lane's `[PROPOSED]` values, adopted in §2.3. |
| 4 | Stamina recovery **curve** | **`UNVERIFIED`.** `GNCharacter.h:164-167` says "refill the pool" without specifying linear vs. delayed vs. thresholded. **I assumed linear and said so.** |
| 5 | Whether 3× loudness = 3× audible distance | **`UNVERIFIED`.** `GNThreat`'s hearing decay was not read. **Needs a PIE measurement, not an argument.** |
| 6 | Whether sprint should always trigger Charge | **Undecided.** The arithmetic says yes (§3). **Nobody has decided it.** |
| 7 | Ladder stamina pool | **Missing from the C++ header.** Levels spec says 3.0 s. §4.2. |
| 8 | Breath-hold pool and the stamina coupling | **Missing from the C++ header.** GDD §12 says they are one system. §4.3. |
| 9 | Whether the chase breaks on hearing, sight, or geometry | **`NOT IN GDD`.** GDD says «дистанция + время» with no mechanism. §4.4 proposes **geometry**, and shows the two GDD rules that make hearing and sight impossible. |
| 10 | `bCanWalkOffLedges` on the **player** | **Levels spec §2.8 states it is on Grandpa only. `GNCharacter.cpp:45` sets it on the player too.** The level spec reasoned around a fact that is not true. **Flagged to its owner; I did not edit their file.** |
| 11 | `AttackDistance` during a chase | `220.0f` (`GNThreat.h:62`) is untuned for a sprinting target and **never observed in PIE** (levels spec §7.3 item 16). |
| 12 | `CHASE_1` break = the factory gate | **`[PROPOSED]`.** `NOT IN GDD` — the GDD names the gate as the destination and does not say it is the escape. |
| 13 | `CHASE_2` placement | **Mid-tower (levels spec §2.9, Z3) adopted.** The GDD's «Фаза 3→4» could also mean the handoff. §1. |
| 14 | A `GN_Grandpa_Anim_…_Charge` playing in PIE | **Never documented** (`AGENTS.md` §4 item 1). The animation asset exists (58,788 B). |
| 15 | `L_TowerNight`, the Z3 crossroads, `LadderVolume` | **None exist.** |
| 16 | Any chase trigger, HUD, or SFX | **None exist.** |

---

*End of `CHASE_SPECS.md`. Written 2026-09-25 by Agent 7 (wave 2). `GDD.md` was not edited. No `Source/`, `Config/`, `Content/`, `Audio/`, or `.uproject` file was touched — the C++ state in §2.1 and §8 was **read**, never written. `subtitles.json` unmodified. No editor, Blender, REAPER, UBT build, llama-server, or ask-eyes was launched.*
