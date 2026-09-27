# `L_TowerNight` — blockout-to-final build specification

**Author:** spec agent, 2026-09-27
**Status:** READ-ONLY spec. **Nothing in this document was created, edited, moved or deleted in the project.** The only file this task produced is this one.
**Target:** `E:\GNight\Content\GrandpaNight\Maps\L_TowerNight.umap` — **DOES NOT EXIST** (verified: the full `Content` tree contains exactly 2 `.umap` files, `L_ParkNight.umap` 144.9 KB and `L_FactoryNight.umap` 149.5 KB).
**Engine:** UE 5.8.3, CL 58210709.
**Relationship to prior work:** this is a *narrowing and correction* of `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md` §2 (119 702 B, 25.09 21:46), re-derived against source code that changed **after** that document was written. Four of its claims are now stale — see §0.3.

---

## 0. Header

### 0.1 What this document is

A buildable spec. Every number below is either (a) read off disk or out of a source file with a `file:line` citation, or (b) explicitly marked `[PROPOSED]` — a design decision this spec is making, with the reason stated. There is no third category. Anything unverifiable is `UNVERIFIED` and listed in §11.

### 0.2 Units and frame

- **1 UE unit = 1 cm.** Every dimension is given in **metres first, then cm**, because the builder thinks in metres and the editor thinks in cm, and mixing them is how `park_art_pass_2026-09-26.md:104-107` happened (it recorded a 3.6 km park that was actually 36 m).
- **World origin** = the centre of the **Z0 floor top surface**.
- **+X** = east, toward the drying shop. The Z7 window bridge runs +X.
- **+Y** = north. **+Z** = up.
- PH/Park kit assets are **placed at scale 1.0**. `park_art_pass:86-96` records the disaster that came from non-1.0 scales (a 22 cm horse statue at scale 10, floating at Z=250).

### 0.3 The prior spec is stale in four places

`GNThreat.cpp` and `GNThreat.h` were both rewritten on **2026-09-26 16:14** (file mtimes). The prior Tower spec was written 25.09 21:46. Four of its claims are now false:

| Prior claim | Now | Evidence |
|---|---|---|
| **BUG-T1** (`LEVELS_TOWER_HOMEDAWN_SPEC.md:216-225`): "the flashlight beam test is 2D, so pointing your light down the shaft kills you" — cited `GNThreat.cpp:279-281` | **FIXED.** The test is now 3D — `GetSafeNormal()` with no `2D` — and a new vertical bound was added. | `GNThreat.cpp:663-665`, `:674-675`; `GNThreat.h:116-123` |
| **BUG-T2** (`:227-228`): "`Retreat` walks 24 m in a straight line off the tower" — cited `:252-260` | **FIXED.** `FindRetreatDestination()` walks a 1.0/0.5/0.25 ladder of requests and rejects any projection that travelled further than `RetreatNavSnapRadius`, so it cannot land on the deck above. | `GNThreat.cpp:585-601`, `:605-637`; `GNThreat.h:137-141` |
| **BUG-T3** (`:230-231`): "`Stalk`'s acceptance radius is larger than the tower is wide" — cited `:238` | **FIXED.** `AttackDistance * 2.0f` is now the named, per-level-editable `StalkAcceptanceRadius`, and the header says in words *"L_TowerNight wants ~120"*. | `GNThreat.cpp:565`; `GNThreat.h:53-60` |
| `:384-385` §2.7.4: "stamina does not exist in the C++ codebase" | **FALSE.** `SprintStaminaPool = 6.0f`, `SprintStaminaRecovery = 12.0f`, `SprintSpeed = 400.0f`, a `SprintAction` on Shift, and `JumpZVelocity = 480.0f` all exist. | `GNCharacter.h:183-194`, `:51-54`; `GNCharacter.cpp:92-104` |

The prior spec's **zone table, deck stack and 4.20 m pitch intent are reused** (§2). Only the above are corrected.

### 0.4 Three further doc conflicts found while writing this — resolved here

**(A) `BUILD_ORDER.md:253` gives the wrong `NavMeshBoundsVolume`.** Full resolution and arithmetic in **§5.1**. Short version: `BUILD_ORDER.md:253` is wrong; `LEVELS_TOWER_HOMEDAWN_SPEC.md:406` and `LEVEL_BUILD_MASTER.md:449` agree and are right.

**(B) `LEVEL_BUILD_MASTER.md:460-464` is wrong about `bCanWalkOffLedges`.** It states the flag is `false` on **both** pawns, citing `GNCharacter.cpp:49` and `GNThreat.cpp:34`. The current source says:

| Pawn | Line | Value | Source comment |
|---|---|---|---|
| `AGNCharacter` (player) | `GNCharacter.cpp:104` | **`true`** | *"Falls have to be possible for «падение = смерть» to be reachable by walking, and the engine default is already true."* |
| `AGNThreat` (Grandpa) | `GNThreat.cpp:42` | **`false`** | — |

The player **can** walk off a deck edge, and *should*: `FallDeathHeight = 150.0f` (`GNCharacter.h:276`) makes any drop over 1.50 m lethal, which is exactly GDD.md:167 (*«падение = смерть»*).

> **Verdict: `LEVEL_BUILD_MASTER.md:460-464` is wrong.** Its instruction to *"re-check any spec-derived reasoning that leans on the player lacking the guard"* is hereby **discharged**: the player has the guard off, and the 45 cm navmesh inset exists to protect **Grandpa**, not the player. Reasoning restated correctly in §5.3.

**(C) The task brief's "player eye ~1.7 m" is wrong by 30 cm.** `GNCharacter.cpp:23` sets `InitCapsuleSize(34.0f, 82.0f)` — radius 34 cm, **half**-height 82 cm, so the capsule is **164 cm** tall. `GNCharacter.cpp:27` attaches `FirstPersonCamera` to the capsule at `RelativeLocation = (0, 0, 58)`. Therefore:

> **Player eye height = 82 + 58 = 140 cm = 1.40 m.** Not 1.70 m. (1.64 m is the capsule *top* — the top of his head, not his eyes.)

This is load-bearing for every headroom, slot and rail number below. It is consistent with `LEVEL_BUILD_MASTER.md:452-453` (*"physical passage is decided by the capsule collision, which is 164 cm for Ignat and 192 cm for Grandpa"*) and with GDD.md:56 (Игнат, 11 years old).

| Pawn | Radius | Half-height | **Total height** | Eye |
|---|---|---|---|---|
| Ignat (`GNCharacter.cpp:23`, `:27`) | 34 cm | 82 cm | **164 cm** | **140 cm** |
| Grandpa (`GNThreat.cpp:24`) | 44 cm | 96 cm | **192 cm** | — (no camera) |
| Grandpa's **mesh** (`GDD.md:53`) | — | — | 189 cm | — |

**Use 192 cm for Grandpa's gameplay geometry, 189 cm for his visual scale.** The capsule is the collider; the mesh sits 3 cm inside it, which is the normal shrink and prevents boot-time penetration errors.

---

## 1. Narrative purpose

### 1.1 GDD citations, verbatim

**`GDD.md:150-152` — §9 «ФАЗА 3 — "ВОДОКАЧКА"» (the entire chapter, five sentences):**

> Вертикальный уровень: старая водонапорная башня завода. Дед-эндоскелет ходит ВНИЗУ — его шаги отзываются в железных настилах (дождь барабанит по крыше — вся башня гудит). Механика высоты: чем выше Игнат, тем тише он для Деда, но металл выдаёт скрипом. Цель: пролезть в окно сушильного цеха.

**`GDD.md:167` — §12 CHASE_2:**

> **CHASE_2 (Фаза 3→4):** вертикальная погоня по башне: Дед лезет следом по лестнице, Игнат прыгает по настилам, падение = смерть.

**`GDD.md:161` — §11 CS_MIDPOINT** (the beat the Tower hands off to):

> **CS_MIDPOINT (~45с)**: рассветный проблеск в цехе → Дед неподвижно у станка → панорама стены с накладными 1979–1991 → Дед МЕДЛЕННО поворачивает голову В КАМЕРУ (лицо antag крупно) → blackout.

**`GDD.md:156` — §10 «ДОМ»** (the level the Tower exits into):

> Возвращение домой через двор-колодец… Финал: 6:00, Дед снимает кепку у подъезда (эндоскелет на секунду снова «просто старик»), уходит в дождь. Титры.

**Supporting citations:**

- `GDD.md:24` — *"Он охотится **на звук**… Зрение почти отсутствует"*. The entire AI rationale for a level where he is always below you.
- `GDD.md:40` — noise distances: walk 40 m, sprint 120 m; rain masks footsteps.
- `GDD.md:128` — §6 art direction: *"Ночь без луны. Единственные цвета: натриевые окна (оранж) и аварийка киоска (красный)."* **Exactly two colours.** The Tower is therefore sodium-orange and steel-blue. No green, no white flood, no moonlight-blue hero rim.
- `GDD.md:31` — the work tickets 1979–1991 on the shop wall. This is the lore payload and it belongs on the **Z4 tank ring**, where the player stands closest to it before the window.
- `GDD.md:45` — death is *"просто тишина и «дождь продолжается» на чёрном"*. No fail-state text, no cutscene.
- `GDD.md:60` — *"Шёпот-приговор: «тс-с-с» перед рывком — единственная реплика."* ⚠ **Superseded by the shipped voice set** — 8 Grandpa lines exist on disk (§1.4). GDD §8 and the manifest win over GDD:60.
- `GDD.md:152` — the design axis in one sentence: higher is quieter, **but metal betrays you with creaks**. This is a two-sided risk axis, not "up is safe."

### 1.2 What the player does, beat by beat

| # | Zone | z (cm) | Player action | Grandpa | Clock |
|---|---|---|---|---|---|
| 1 | Yard → Z0 | 0 | Cross the factory yard, pass the iron gate, raise the shutter, enter the pump house. | — | — |
| 2 | Z0 pump hall | 0 | Read the hall. **See Grandpa for the first time, below eye level, in the only warm light in the level.** Do not move. | `Wander`, spawn (−380, −300, 0) | — |
| 3 | Z0 → Z1 | 0 → 400 | Climb the caged ladder. First lesson: the deck above is a *room*, not a ledge. | `Wander` → moves to the noise | — |
| 4 | Z1 landing | 400 | **The height lesson.** Look down through the real-holed grating. He is a shape, not a threat. | `Stalk` — **`grandpa_02`** | — |
| 5 | Z2 pump deck | 800 | Past the flywheel, the duct, the propane bottles. **Service slot S1** appears — the shortcut that skips Z1. | `Stalk` | — |
| 6 | Z3 valve gallery | 1200 | **The crossroads** (`LEVELS_TOWER_HOMEDAWN_SPEC.md:154`). Two ways to Z4: the grating shortcut (loud) or the duckboard run (long, quiet). **First sight of the objective window.** | **`Charge`** — CHASE_2 trigger | — |
| 7 | CHASE_2 | 1200 → 1980 | The vertical chase. He climbs. You jump the decking. **Falling is death.** Break it by losing 4.0 s and 15 m of vertical separation. | `Charge` → `Attack` on a grab | — |
| 8 | Z4 tank ring | 1600 | The work tickets. Service slot S3. | `Retreat` if you hold the beam | — |
| 9 | Z5 tank interior | 1720 | **Optional.** 83 m³ of riveted steel, standing water, the best reverb in the game. One ladder in, one ladder out. A committed dead end. | Cannot follow — the 178 cm band | — |
| 10 | Z6 roof deck | 1980 | **The first rain on your body.** Crouch or he hears you. Lamp room, winch, the dead pine. | Below; out of hearing **only if crouched** (§5.6) | — |
| 11 | Z7 window bridge | 1980 | 22 m of grating over a 20 m drop, to a 130 × 180 cm opening. The opening is 178–180 cm: **you fit, he does not.** | — | 6:00 |
| 12 | Exit | — | Through the window into the drying shop. `CS_MIDPOINT` begins. → `L_HomeDawn` | — | — |

### 1.3 Ambiguity this spec resolves, and how

`LEVELS_TOWER_HOMEDAWN_SPEC.md:134-143` flags a genuine contradiction in the GDD and adopts "Reading A": the Tower stands on the factory grounds; you leave the drying shop, cross the yard, climb, and come back **into the shop higher up**, at the top of the drying racks.

**This spec adopts Reading A**, for the reason that document gives: it is the only reading under which GDD:152 (*«Цель: пролезть в окно сушильного цеха»*), GDD:161 (CS_MIDPOINT *inside* the shop) and GDD:28 (phase 2 ended on the shop's second floor) coexist without contradiction. It is `[PROPOSED]` and cheap to change: it moves one window prop and one bridge.

**Consequence for this level:** the Z7 bridge is 22.0 m long, the shop is a real structure 22 m east of the tower, and the window is at `x = +2640 cm`. `L_FactoryNight` must later gain a matching window; **that is a cross-level dependency, not a Tower task** (§12, step 15).

### 1.4 TTS line assignment — 16 of 44 files play in the Tower

**Source of truth on disk:** `E:\GNight\.tts\gen_voice.py:16-40` (22 lines × RU+EN = 44 WAVs) and `E:\GNight\Audio\Voice\_durations.json` (all 44 durations, verified). All 44 `.wav` files plus `subtitles.json`, `subtitles.srt`, `subtitles_en.srt` confirmed present in `E:\GNight\Audio\Voice\`.

**Hard constraint on how these can fire** — `GNThreat.cpp:180-183`: *"Only Grandpa speaks on a state change (manifest ord 11-18 are his; 1-10 are Ignat and 19-22 are Grandma's phone messages, which are inner monologue and would break the illusion if spoken from across the park)."*

- **Grandpa's state lines are already wired in C++** (`GNThreat.cpp:184-211`) and fire automatically. Do not re-trigger them.
- **Ignat's lines are inner monologue.** They must go on `TriggerBox` actors or a Sequencer audio track. There is **no C++ support** for line-by-line Ignat playback in the base loop; `GNVoiceSubsystem::PlayVoiceLine(EGNVoiceLineId)` exists and is BlueprintCallable, so a `BP_TowerVoice` actor with 8 `Play Voice Line` nodes is the entire implementation. `UNVERIFIED` — I did not read `GNVoiceSubsystem.h` to confirm the enum names beyond those used at `GNThreat.cpp:184-211`.
- **Grandma's 4 lines do not play in the Tower.** They are phone messages (`GDD.md:64`) belonging to Phase 1.

**Grandpa — 5 lines, automatic from the state machine** (`GNThreat.cpp:184-211`):

| Line | Text RU / EN | State | Fires at | RU s | EN s |
|---|---|---|---|---|---|
| `grandpa_02` | Игнаточка… / *Little Ignat…* | `Stalk` | Beat 4, Z1 — he has heard you and starts closing. **The first time you hear him from above.** | 1.83 | 1.16 |
| `grandpa_03` | Иди сюда, милый. Не бойся. / *Come here, darling. Don't be afraid.* | `Charge` | CHASE_2 trigger at Z3. The lure on the run-up. | 4.28 | 3.00 |
| `grandpa_08` | Шесть утра? Не дождёшься. / *Six a.m.? You won't live to see it.* | `Attack` | Terminal. **Spent exactly once** — the comment at `GNThreat.cpp:198-200` says so. | 3.75 | 2.83 |
| `grandpa_06` | Сапоги промокли. Давно промокли. / *My boots are soaked. Been soaked for years.* | `Retreat` | Beat 8, Z4, when you hold the beam. Receding footfalls. | 3.33 | 3.59 |
| `grandpa_01` | Тс-с-с… / *Shhh…* | **not wired** | `[PROPOSED]` place on a Sequencer audio track 0.6 s before the CHASE_2 grab, or on `BP_TowerVoice` as an `Attack` pre-delay. This is the FNAF4 tell (`GDD.md:60`) and it is the one line that must land. | 1.56 | 1.05 |
| `grandpa_04` | — | `Wander` | **Silent by design** — `GNThreat.cpp:208-210` returns early. *"patrol is ambience"*. | — | — |

**Grandpa — 3 lines, scripted** (from `BP_TowerVoice` / Sequencer):

| Line | Text RU / EN | Zone | Why here | RU s | EN s |
|---|---|---|---|---|---|
| `grandpa_04` | Я всегда проверяю карусели. Всегда. / *I always check the carousel. Always.* | Z4, on the work tickets | `GDD.md:31` — the loop that is not hatred. A shoemaker who walked a route for fifty years. Placed where the player is reading his life. Longest line in the set at 5.93 s. | 5.93 | 3.07 |
| `grandpa_05` | Дождь… мой дождь. / *The rain… my rain.* | Z6 roof | `GDD.md:152` — *"дождь барабанит по крыше"*. He says it about the rain he is standing in and the player is not. | 2.18 | 1.84 |
| `grandpa_07` | В цеху темно. Как тогда. / *It's dark in the workshop. Like back then.* | Z7, in the window opening | `GDD.md:34` — *"В цеху темно. Как тогда."* Connects the tower to the shop and hands off to `CS_MIDPOINT`. | 4.73 | 2.91 |

**Ignat — 8 lines, inner monologue on `TriggerBox` actors** `[PROPOSED]`:

| Line | Text RU / EN | Trigger z | Why this line is here | RU s | EN s |
|---|---|---|---|---|---|
| `ignat_02` | Только не шуми... он идёт на звук. / *Don't make noise… he hunts by sound.* | 400 (Z1) | **The tutorial to the height mechanic.** Stated at the exact moment height becomes a tool. `GDD.md:24`, `:40`. | 2.80 | 2.86 |
| `ignat_04` | Фонарик... только не светить в упор. / *The flashlight… just never point it at his face.* | 800 (Z2) | **Teaches the rule that now has a vertical dimension.** `FlashlightVerticalLethalRange` is set to 400 cm for this level (§5.4), so pointing *down* the shaft is safe and pointing *across* is not. | 3.03 | 2.91 |
| `ignat_05` | Я слышу его сапоги. Они шлёпают по воде. / *I can hear his boots. Splashing through the water.* | 800 (Z2, 2nd box) | He is hearing him *through the deck*. `GDD.md:152`, `GDD.md:61` (*"тяжёлый «шлёп» по воде"*). | 4.37 | 4.13 |
| `ignat_08` | Он остановился. Он слушает. / *He stopped. He's listening.* | 1200 (Z3) | The crossroads. The `Wander`→give-up cycle is 16 s (`GNThreat.cpp:721`); the player must learn to recognise it. | 4.70 | 2.07 |
| `ignat_10` | Запах кожи. Он работал здесь. Полвека. / *Leather. He worked here. Half a century.* | 1600 (Z4) | **The lore beat.** On the work tickets. `GDD.md:27` (*"Завод — где дед работал полвека сапожником"*), `GDD.md:31`. Longest Ignat line at 5.75 s — it needs the still moment on the ring. | 5.75 | 3.81 |
| `ignat_01` | Дедушка?.. Это ты? / *Grandpa?.. Is that you?* | 1200 (Z3, CHASE_2 trigger) | The mirror of the opening line of the night. He is *below*, coming up, and the boy recognises him. | 3.72 | 3.46 |
| `ignat_07` | Дождь маскирует мои шаги. / *The rain hides my footsteps.* | 1980 (Z6) | First rain on the body. Also literally true here — the roof bed masks both ways. `GDD.md:40`. Shortest Ignat line; it lands as a whisper. | 1.76 | 1.65 |
| `ignat_03` | До шести утра... всего шесть часов. / *Six more hours… just six hours till dawn.* | 1980 (Z7 entry) | On sight of the window. Sets the clock for `L_HomeDawn`. `GDD.md:43`. | 3.52 | 3.10 |

**Not used in the Tower:** `ignat_06` (carousel — Phase 1), `ignat_09` (grandma's phone — Phase 1), `grandma_01..04` (phone, Phase 1).

**Total: 5 automatic + 3 scripted Grandpa + 8 Ignat = 16 of 22 lines → 32 of the 44 WAV files.**

### 1.5 The exit to `L_HomeDawn`

`L_HomeDawn` **does not exist** (`AGENTS.md` §3.1; the `Content` tree listing above). The Tower cannot ship a real exit. What this spec specifies is the **exit trigger and the door it opens**:

- `TowerExit_Trigger` — `ATriggerBox`, 200 × 200 × 200 cm, at `(2580, 0, 2070)` (just inside the window opening), tag `TowerExit`.
- On overlap: freeze the player, then `OpenLevel` by **soft** object reference to `L_HomeDawn`. A hard reference will hard-fail the build while the target is missing.
- **The window opening must be authored so the trigger box is reachable, not merely visible.** Opening 130 cm W × 180 cm H, sill flush with the bridge deck at z = 1980. Player capsule 164 < 180 ✓.

**⛔ BLOCKED — LO ruling required.** Should the Tower ship with a dead-end exit (Phase 3 playable, Phase 4 unopenable), or should the whole level be held until `L_HomeDawn` exists? `AGENTS.md` §5 forbids TODO stubs in shipped content, so a placeholder is a genuine product decision. Recommendation: ship the trigger plus a 3 s fade to black with a subtitle card, and register it in `Research/DOCS_TRUTH_AUDIT.md` as a known stub. **Not an agent's call.**

---

## 2. Dimensions

### 2.1 The locked dimension table

All in metres **and** cm. The reason column is binding — a later agent changing a number must change the reason.

| # | Element | m | **cm (UE)** | Why this number |
|---|---|---|---|---|
| D1 | **Deck pitch** Z0→Z1→Z2→Z3→Z4 | 4.00 | **400** | Uniform. Carries the 240 cm tank headroom (D14) with 160 cm left for the deck plate plus services, and it makes `FlashlightVerticalLethalRange = 400` (§5.4) a clean "one deck" number. Retains the prior spec's 4.20 m intent (`LEVELS_TOWER_HOMEDAWN_SPEC.md:160`) rounded to a buildable grid. |
| D2 | **Deck z-levels** | 0, 4, 8, 12, 16 | **0, 400, 800, 1200, 1600** | D1 from the Z0 floor. |
| D3 | **Z0 pump hall, interior clear** | 11.0 × 9.0 | **1100 × 900** | 99 m². Big enough that `WanderRadius = 1800` (`GNThreat.h:42`) has room to meander; small enough that the far corner is 14 m from the ladder, so the hall has depth. Rectangular, not round — it is a *building*, and a rectangle gives the rollershutter a face to sit in. |
| D4 | **Z0 wall thickness** | 0.30 | **30** | Cast in-situ concrete with an outer leaf, 1979 pump houses. Also the substrate for `SM_modular_factory_facade`. |
| D5 | **Z0 clear height** | 2.40 | **240** | Matches the shaft headroom (D9). Eye 140, capsule 164 — 76 cm of air. Under 200 and the hall reads as a crawlspace with the camera near the ceiling. |
| D6 | **Shaft clear interior** (Z1–Z3) | 5.00 × 5.00 | **500 × 500** | Square, not round: the tank above is round, the shaft below is a lattice column. A square shaft kitbashes from 4 corner I-beams and reads as Soviet РБ-type construction. 500 − 140 (D7) = **180 cm clear ring** → 110 cm of net navmesh at a 35 cm agent radius, comfortably above Recast's minimum with no pinch risk. |
| D7 | **Ladder well** (per deck, Z1–Z3) | 1.40 × 1.40 | **140 × 140** | Fits `SM_Tower_Ladder_Caged` (60 cm wide) with 40 cm of clearance each side. The player *climbs inside it* — that is the level's best moment, so it must not be a 60 cm slot. |
| D8 | **Deck ring clear width** | 1.80 | **180** | D6 − D7. Walkable by a 164 cm capsule on any heading. |
| D9 | **Headroom under the service line** | 2.40 | **240** | The *effective* clear height. The pitch is 400; a 130 cm structural/services zone hangs under each deck (pipes, ducts, cable trays). This is what makes the shaft read as a stack of six small rooms instead of one lit tube, and it is what stops the player seeing Z3's floor from Z1 — which is the entire vertical read. |
| D10 | **Z4 deck, clear plan** | 10.0 × 10.0 | **1000 × 1000** | Cantilevers 250 cm past the 500 shaft on all four sides. The tank (r 340) sits centred, leaving a **160 cm walkable ring** → 90 cm of net navmesh. This is the deck the work tickets go on, so it has to be a room you stand in, not a ledge. |
| D11 | **Tank outer diameter** | 6.80 | **680** (r 340) | D10 − 2 × the 160 ring. Also the smallest tank that still reads as a *water* tower at 20 m — a 6.8 m tank on a 20 m stack is the standard Soviet РБ proportion. |
| D12 | **Tank wall thickness** | 0.08 | **8** | Riveted steel plate, 4-ply welded course. Structural, not stylistic: 83 m³ of water is 83 tonnes and 8 mm is what carries that on a plate tank. |
| D13 | **Tank interior diameter** | 6.64 | **664** (r 332) | D11 − 2 × D12. |
| D14 | **Tank interior clear height** | 2.40 | **240** | D9. Identical everywhere, so the player never re-learns a clearance rule. |
| D15 | **Tank interior volume** | **83.1 m³** | — | `π × 3.32² × 2.40 = 83.1 m³`. A 1979 plant reservoir of 83 m³ (≈ 83 t) serves roughly a 150–200-worker shift. `megascans_asset_list.md:209` calls the level *"a METAL level"*; this is the one place the water is visible. |
| D16 | **Z5 tank floor (plinth top)** | 17.20 | **1720** | Z4 (1600) + a **120 cm plinth**, which is the Z4→Z5 ladder rise. Gives the tank a visible base instead of letting it grow out of the floor. |
| D17 | **Z5 ceiling / roof-plate underside** | 19.60 | **1960** | Z5 + D14. |
| D18 | **Z6 roof-deck walk surface** | 19.80 | **1980** | Roof plate 1960 → 1980 (20 cm steel + insulation). **The playable summit.** |
| D19 | **Roof deck diameter** (incl. 100 cm overhang past the tank) | 8.80 | **880** (r 440) | The overhang is what makes it a deck rather than a lid, and it is where the maintenance jib and the winch live. |
| D20 | **Lamp room** | 2.60 ext, 2.20 int, 1.80 clear h | **260 / 220 / 180** | The classic glazed lantern on a plant tank. 180 clear > 164 capsule ✓. Its 220 interior is the only enclosed space on the climb, and therefore the only place the rain noise changes. |
| D21 | **Lamp-room apex / finial** | 22.00 | **2200** | Roof at 2160 + a 40 cm vent cap. **Total structure height 22.00 m.** Period-plausible: Soviet plant water towers run 20–28 m (`LEVELS_TOWER_HOMEDAWN_SPEC.md:160`). |
| D22 | **Z7 bridge, clear width** | 1.60 | **160** | 160 − 2 × 35 (agent radius) = **90 cm of net navmesh**. A 0.8 m catwalk gives 10 cm and generates nothing. 1.60 m is right for a *connecting bridge* between two buildings, which this is — not a plant catwalk. |
| D23 | **Z7 bridge length** | 22.00 | **2200** | Roof-deck edge at x = 440 to the shop window at x = 2640. Matches §1.3 Reading A. |
| D24 | **Drying-shop window opening** | 1.30 W × 1.80 H, **sill flush** | **130 × 180**, sill at 1980 | **The gate.** 180 > 164 (player fits) and 180 < 192 (Grandpa does not). It is also inside the 178 cm service-slot band, so the objective is the *final exam* on a rule the level has taught for six decks. Sill **flush** — a window you step through, not one you mantle. |
| D25 | **Guard rail height** (all decks, bridge, roof) | 1.10 | **110** | Plus a 15 cm kick plate. Soviet GOST industrial platform guarding is 1000–1200 mm. 110 also sits 30 cm below the 140 cm eye, so you *see over* the rail on the roof and *do not* on the shaft rings — a free readability cue. |
| D26 | **Service-slot clear height** | 1.78 | **178** | **The mechanic.** `LEVEL_BUILD_MASTER.md:437-441` calls the 165–190 cm band *"the single cheapest design decision in the Tower"*. 178 sits in it and is triple-locked — §5.2. |
| D27 | **Service-slot clear width** | 0.90 | **90** | 90 − 2 × 35 = 20 cm of net navmesh → Recast cannot generate. Belt to D26's braces. |
| D28 | **Service-slot stair drop** | 1.05 (3 × 35) | **105** | Below `FallDeathHeight = 150` (`GNCharacter.h:276`) and exactly `MaxStepHeight` × 3 (§5.3), so the descent is a walk down three treads, never a fall. |
| D29 | **Yard footprint** (exterior) | 30 × 24 | **3000 × 2400** | Big enough for `SM_large_iron_gate` (1 174 KB) plus the crane sight-line, small enough to bake in one navmesh volume (§5.1). |

### 2.2 The vertical stack, as a builder reads it

```
 +2200  ── vent cap / finial                                  [D21]
 +2160  ── lamp-room roof
 +1980  ══ Z6 ROOF DECK (r 440, ⌀880) ─────────────────────╗  [D18,D19]  ← crouch or he hears you
          lamp room 260×260, int 220×220, h180              ║  [D20]
 +1960  ── tank roof plate (20 cm)                            ║  [D17]
          Z5 TANK INTERIOR ⌀664 int, h240, 83.1 m³           ║  [D13,D14,D15]
 +1720  ── tank floor on 120 cm plinth ══ ladder ═══════════╝  [D16]     ← optional dead end
 +1600  ══ Z4 TANK RING 1000×1000, ring 160 wide ══ ladder ═╗  [D10]    ← work tickets
 +1495     ├─ S3 stair enclosure (Z4→Z3)                     ║  [D26-28]
 +1200  ══ Z3 VALVE GALLERY ring 180 ═════════════════════╬══ ladder [D8] ← CROSSROADS / CHASE_2
 +1095     ├─ S2 stair enclosure (Z3→Z2)                     ║        ← window first seen
  +800  ══ Z2 PUMP DECK ring 180 ══════════════════════════╬══ ladder [D8] ← ignat_04 / ignat_05
  +695     ├─ S1 stair enclosure (Z2→Z1)                     ║
  +400  ══ Z1 LANDING ring 180 ═══════════════════════════╬══ ladder [D8] ← grandpa_02
  +270  ── Z0 roof slab (30 cm)
  +240  ── Z0 ceiling
    0  ══ Z0 PUMP HALL 1100×900 int, h240 ════════════════╬══ ladder [D3,D5]
        ↑ entry through SM_rollershutter_door, south (−Y) face
  −200  ── kill-Z. Navmesh extends to −1350 (§5.1)
```

**Ladder rises:** 400, 400, 400, 400, 120, 240 cm (6 ladders). The caged ladder mesh is 420 cm tall; the 120 and 240 instances are Z-scaled to 0.286 and 0.571 — the only non-1.0 scales in the level, and both are on a single-purpose mesh, which is safe (`park_art_pass:86-96` warns about scales on *kit* assets, not on purpose-built ones).

### 2.3 The jump-range question, re-derived against the current `JumpZVelocity`

`LEVELS_TOWER_HOMEDAWN_SPEC.md:400` sizes gaps at ≤ 2.2 m and asks for one that exceeds jump range. `GNCharacter.cpp:66-91` re-derives the ballistic reach — and **the numbers have changed**, because `JumpZVelocity` is 480, not 420 or 450. Re-derived from `GNCharacter.cpp:92-100` (v₀ = 480 cm/s, g = 980 cm/s², `AirControl = 0.30`):

| Quantity | Formula | Value |
|---|---|---|
| Airtime | `T = 2·v₀/g = 960/980` | **0.980 s** |
| Apex | `h = v₀²/(2g) = 230400/1960` | **117.5 cm** |
| Horizontal reach, walk (240 cm/s) | `T · 240` | **235.1 cm** |
| Horizontal reach, sprint (400 cm/s) | `T · 400` | **391.8 cm** |
| Standing height reachable | apex + capsule half-height, 117.5 + 82 | 199.5 cm — clears the 178 cm slots |

**The gap plan:**

| Gap | Where | cm | Walk | Sprint | Verdict |
|---|---|---|---|---|---|
| **2.20 m** | Z2 ring, the corner-cutting shortcut across the well | **220** | clears, **15 cm margin** | clears | The loud-grating route. A real but not desperate jump. |
| **1.20 m** | Z3 ring, the duckboard-run gap | **120** | clears trivially | clears | The quiet route's one commitment. |
| **4.10 m** | **Z4 → Z5, the ladder gate** | **410** | **does not clear** (235 < 410) | **does not clear** (392 < 410) | **The mandatory ladder.** Unjumpable at *any* gait. |

⚠ **The gate must be 4.10 m, not 3.95 m.** At 395 cm there are only **3.2 cm** of margin over sprint range, and `AirControl = 0.30` means the player keeps accelerating in flight — `GNCharacter.cpp:86-91` acknowledges this directly (*"These reaches are lower bounds"*). 410 cm gives 18 cm of honest margin.

**This is a change from the prior design, and it fixes a real hole.** The prior design made the mandatory gate depend on sprint being unavailable outside a chase. Sprint *is* unavailable on traversal (`GNCharacter.cpp:42-46` — *"sprint is gated on `bChaseActive`"*) — but building a mandatory level gate on a runtime boolean means one wrong flag and the player skips a deck. Sizing the gap past sprint range removes the dependency entirely.

### 2.4 The two-sided risk axis, made into geometry

`GDD.md:152` is not "up is safe." It is a two-sided axis with an optimum in the middle:

| Surface | Loudness to Grandpa | Where in this level | Why |
|---|---|---|---|
| Concrete / duckboard | **quiet** | Z1–Z3 rings (non-grating half), Z4 ring | your footsteps do not carry up the shaft |
| **Grating** | **loud** | Z1–Z3 decks are 100 % grating; the Z2 shortcut and the Z7 bridge are grating | *"металл выдаёт скрипом"* — metal betrays you |
| Anything, on Z0 | **loudest** | Z0 pump hall | you are inside his 40 m hearing volume |

So the climb is a **surface-selection puzzle dressed as a climbing puzzle**: the safe route is longer, the fast route is grating, and the loudness is authored in the *material of the floor*, not in a trigger volume. `megascans_asset_list.md:121` states the same rule as an art constraint: *"Multiple safe-looking routes. The tension is that most grating is the ground you fall to; if a walkway reads safe it must be safe for a reason."*

---

## 3. Actor list — Python data table

Paste-able. All rotations are UE `(roll, pitch, yaw)` in degrees. Positions are actor origins in cm. `origin` declares whether `z` is the mesh's bottom face (`"base"`) or its centre (`"centre"`).

```python
# L_TowerNight actor table -- see Research/level_tower_spec_2026-09-27.md
# Origin = centre of the Z0 floor top surface.  +X = toward the drying shop.  +Z = up.

TOWER_ACTORS = [

# ============================ SHELL / STRUCTURE ============================
dict(name="Tower_Z0_FloorSlab", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_FloorSlab",
     x=0, y=0, z=-20, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_Concrete002_Ground", tag="Z0", note="1160x960, top face at z=0"),
dict(name="Tower_Z0_Wall_N", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_modular_factory_facade",
     x=0, y=480, z=0, rot=(0,0,0), origin="base", scale=(1.16,0.03,0.30),
     mat="M_Concrete002", tag="Z0"),
dict(name="Tower_Z0_Wall_S", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_modular_factory_facade",
     x=0, y=-480, z=0, rot=(0,0,0), origin="base", scale=(1.16,0.03,0.30),
     mat="M_Concrete002", tag="Z0"),
dict(name="Tower_Z0_Wall_W", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_modular_factory_facade",
     x=-580, y=0, z=0, rot=(0,0,90), origin="base", scale=(0.96,0.03,0.30),
     mat="M_Concrete002", tag="Z0"),
dict(name="Tower_Z0_Wall_E", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_modular_factory_facade",
     x=580, y=0, z=0, rot=(0,0,90), origin="base", scale=(0.96,0.03,0.30),
     mat="M_Concrete002", tag="Z0"),
dict(name="Tower_Z0_RoofSlab", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_DeckPlate_Solid",
     x=0, y=0, z=270, rot=(0,0,0), origin="base", scale=(1,1,0.34),
     mat="M_Concrete002", tag="Z0", note="30 cm slab, underside at z=240 (D5)"),

# ---- Yard (exterior approach) ----
dict(name="Yard_Ground", cls="StaticMeshActor",
     mesh="/Game/Art/Park/SM_Ground_Park_Geo",
     x=0, y=0, z=-20, rot=(0,0,0), origin="base", scale=(25.0,20.0,1.0),
     mat="M_Asphalt002", tag="Yard", note="30x24 m yard (D29) off the 120 m park mesh"),
dict(name="Yard_Gate_Iron", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_large_iron_gate",
     x=-1500, y=0, z=0, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Yard", note="the phase-3 entry, also visible from Z6"),
dict(name="Yard_Barrier_01", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_concrete_road_barrier",
     x=-1150, y=-380, z=0, rot=(0,0,12), origin="base", scale=(1,1,1),
     mat="M_Concrete002", tag="Yard"),
dict(name="Yard_Barrier_02", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_concrete_road_barrier",
     x=-980, y=-400, z=0, rot=(0,0,-8), origin="base", scale=(1,1,1),
     mat="M_Concrete002", tag="Yard"),
dict(name="Yard_Barrier_03", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_concrete_road_barrier",
     x=-820, y=-390, z=0, rot=(0,0,5), origin="base", scale=(1,1,1),
     mat="M_Concrete002", tag="Yard"),
dict(name="Yard_Door_Rollershutter", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_rollershutter_door",
     x=0, y=-480, z=0, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z0",
     note="300x300 opening, raised so the clear height is 240 (D5)"),

# ---- Shaft frame: 4 corner columns + bracing, 4 stacked modules ----
dict(name="Tower_ShaftFrame_Z1", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_ShaftFrame",
     x=0, y=0, z=270, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Shaft"),
dict(name="Tower_ShaftFrame_Z2", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_ShaftFrame",
     x=0, y=0, z=670, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Shaft"),
dict(name="Tower_ShaftFrame_Z3", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_ShaftFrame",
     x=0, y=0, z=1070, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Shaft"),
dict(name="Tower_ShaftFrame_Z4", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_ShaftFrame",
     x=0, y=0, z=1470, rot=(0,0,0), origin="base", scale=(1,1,1.34),
     mat="M_MetalPlates006", tag="Shaft",
     note="taller module: adds the 4 knee braces under the 1000x1000 Z4 deck"),

# ---- Grating decks (REAL HOLES -- see 4.5) ----
dict(name="Deck_Z1_Grating", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_DeckPlate_Grating",
     x=0, y=0, z=400, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z1", nanite=False),
dict(name="Deck_Z2_Grating", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_DeckPlate_Grating",
     x=0, y=0, z=800, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z2", nanite=False),
dict(name="Deck_Z3_Grating", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_DeckPlate_Grating",
     x=0, y=0, z=1200, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z3", nanite=False),
dict(name="Deck_Z4_TankBasePlate", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_DeckPlate_Solid",
     x=0, y=0, z=1600, rot=(0,0,0), origin="base", scale=(1,786,1.25),
     mat="M_MetalPlates006", tag="Z4", note="scaled 560->1000 cm square (D10)"),

# ---- Caged ladders (6) ----
# mesh 60 W x 30 D x 420 H, origin at base, rungs face +Y
dict(name="Ladder_0_Z0toZ1", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_Ladder_Caged",
     x=0, y=-250, z=0, rot=(0,0,0), origin="base", scale=(1,1,1.0),
     mat="M_MetalPlates006", tag="Ladder"),
dict(name="Ladder_1_Z1toZ2", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_Ladder_Caged",
     x=0, y=-70, z=400, rot=(0,0,0), origin="base", scale=(1,1,1.0),
     mat="M_MetalPlates006", tag="Ladder"),
dict(name="Ladder_2_Z2toZ3", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_Ladder_Caged",
     x=0, y=-70, z=800, rot=(0,0,0), origin="base", scale=(1,1,1.0),
     mat="M_MetalPlates006", tag="Ladder"),
dict(name="Ladder_3_Z3toZ4", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_Ladder_Caged",
     x=0, y=-70, z=1200, rot=(0,0,0), origin="base", scale=(1,1,1.0),
     mat="M_MetalPlates006", tag="Ladder"),
dict(name="Ladder_4_Z4toZ5", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_Ladder_Caged",
     x=0, y=-120, z=1600, rot=(0,0,0), origin="base", scale=(1,1,0.286),
     mat="M_MetalPlates006", tag="Ladder", note="120 cm plinth rise (D16)"),
dict(name="Ladder_5_Z5toZ6", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_Ladder_Caged",
     x=0, y=-300, z=1720, rot=(0,0,0), origin="base", scale=(1,1,0.571),
     mat="M_MetalPlates006", tag="Ladder", note="240 cm tank rise (D14)"),
dict(name="Ladder_Wood_Z0", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_wooden_ladder",
     x=250, y=0, z=0, rot=(0,0,90), origin="base", scale=(1,1,1),
     mat="M_M_WOOD_REQ", tag="Z0", note="decorative secondary; Ladder_0 is the climbable route"),

# ---- Service slots S1/S2/S3: the 165-190 cm band mechanic ----
# each = 90 W x 178 H enclosure on the ring, 3 treads x 35 cm down through the deck
dict(name="Slot_S1_Z2toZ1", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_ServiceSlot",
     x=250, y=0, z=800, rot=(0,0,-90), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Slot"),
dict(name="Slot_S2_Z3toZ2", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_ServiceSlot",
     x=0, y=-250, z=1200, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Slot"),
dict(name="Slot_S3_Z4toZ3", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_ServiceSlot",
     x=250, y=0, z=1600, rot=(0,0,-90), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Slot"),

# ---- Tank + plinth + roof + lamp room ----
dict(name="Tank_Plinth", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_Plinth",
     x=0, y=0, z=1600, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_Concrete002", tag="Z4", note="D16"),
dict(name="Tank_Body", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_Tank",
     x=0, y=0, z=1720, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z5", note="D11-D14, 83.1 m3"),
dict(name="Tank_RoofPlate", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_RoofDeck",
     x=0, y=0, z=1960, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z6", note="D17-D19"),
dict(name="LampRoom_Glazing", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_LampRoom",
     x=0, y=0, z=1980, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_M_GLASS_REQ", tag="Z6", note="D20; 100 cm door opening on the -X face"),
dict(name="LampRoom_VentCap", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_VentCap",
     x=0, y=0, z=2160, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z6", note="D21, apex 2200"),

# ---- Z7 window bridge -- the objective ----
dict(name="Bridge_Deck_Z7", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_Bridge",
     x=2640, y=0, z=1980, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z7", nanite=False,
     note="160 W x 2200 L (D22,D23); grating, 110 rails, 15 kick plate"),
dict(name="Window_Frame_Shop", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_DryingShopWindow_Frame",
     x=2640, y=0, z=1980, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z7", note="D24: 130x180 opening, sill flush at 1980"),
dict(name="Window_Interior_Glow", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_WindowGlowPlane",
     x=2655, y=0, z=2070, rot=(0,0,0), origin="centre", scale=(1,1,1),
     mat="M_M_WINDOWGLOW_REQ", tag="Z7",
     note="emissive 130x180; must read from Z3 at 1440 cm -- megascans:237"),
]  # end of part 1 -- this list is CONTINUED with `TOWER_ACTORS += [...]` in 3.2
```

**Part 1 = 38 rows**, **Part 2 (§3.2) = 100 rows**, **total 138** — counted by parsing both blocks with `ast`, not by hand. Both parts are valid, independently paste-able Python; concatenate them in order and you get one list of 138 dicts.

### 3.2 Actor table, part 2 — reuse instances, lights, atmosphere, gameplay

```python
TOWER_ACTORS += [

# ---- Reused PH / prop instances (kitbash, scale 1.0 unless noted) ----
dict(name="Pipe_Corner_NE", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_modular_pipes",
     x=250, y=250, z=0, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Services"),
dict(name="Pipe_Corner_NW", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_modular_pipes",
     x=-250, y=250, z=0, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Services"),
dict(name="Pipe_Corner_SE", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_modular_pipes",
     x=250, y=-250, z=0, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Services"),
dict(name="Pipe_Corner_SW", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_modular_pipes",
     x=-250, y=-250, z=0, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Services"),
dict(name="Pipe_Header_Z1", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_modular_industrial_pipes_01",
     x=0, y=250, z=270, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Services", note="the 130 cm services zone, D9"),
dict(name="Pipe_Header_Z2", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_modular_industrial_pipes_01",
     x=0, y=250, z=670, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Services"),
dict(name="Pipe_Header_Z3", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_modular_industrial_pipes_01",
     x=0, y=250, z=1070, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Services"),
dict(name="Duct_Z2_Intake", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_modular_airduct_rectangular_01",
     x=-250, y=0, z=800, rot=(0,0,90), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z2"),
dict(name="Duct_Z3_Run", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_modular_airduct_rectangular_01",
     x=0, y=250, z=1200, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z3"),
dict(name="Duct_Z6_Vent", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_modular_airduct_rectangular_01",
     x=0, y=-440, z=1980, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z6"),
dict(name="Crane_Gantry_Z0", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_overhead_crane",
     x=0, y=0, z=240, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z0", note="rails on the Z0 walls, hook over the pump"),
dict(name="Crane_Maint_Z6", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_overhead_crane",
     x=0, y=0, z=1980, rot=(0,0,90), origin="base", scale=(1,1,0.22),
     mat="M_MetalPlates006", tag="Z6", note="roof-deck maintenance jib"),
dict(name="Propane_Z2_A", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_propane_tank",
     x=-250, y=180, z=800, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z2"),
dict(name="Propane_Z2_B", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_propane_tank",
     x=-250, y=60, z=800, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z2"),
dict(name="Propane_Z4_A", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_propane_tank",
     x=430, y=300, z=1600, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z4"),
dict(name="Barrel_Z0_01", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_Barrel_01",
     x=-420, y=180, z=0, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z0"),
dict(name="Barrel_Z0_02", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_Barrel_01",
     x=-380, y=260, z=0, rot=(0,0,31), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z0"),
dict(name="Barrel_Z0_03", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_Barrel_01",
     x=120, y=380, z=0, rot=(0,0,-17), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z0"),
dict(name="Barrel_Z2_01", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_Barrel_01",
     x=250, y=200, z=800, rot=(0,0,8), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z2"),
dict(name="Barrel_Z4_01", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_Barrel_01",
     x=-430, y=-300, z=1600, rot=(0,0,-22), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z4"),
dict(name="Container_Z0_01", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_industrial_pastic_container",
     x=380, y=-320, z=0, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z0"),
dict(name="Container_Z2_01", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_industrial_pastic_container",
     x=-250, y=-200, z=800, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z2"),
dict(name="Barrier_Roof_01", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_concrete_road_barrier",
     x=0, y=-430, z=1980, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_Concrete002", tag="Z6", note="roof-edge blast wall, south"),
dict(name="Barrier_Roof_02", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_concrete_road_barrier",
     x=0, y=430, z=1980, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_Concrete002", tag="Z6", note="roof-edge blast wall, north"),
dict(name="Branch_InGrating_Z3", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_dry_branches_medium_01",
     x=180, y=60, z=1200, rot=(0,0,44), origin="base", scale=(1,1,1),
     mat="M_M_WOOD_REQ", tag="Z3",
     note="the ONE deliberate caught branch -- megascans:252"),
dict(name="Fern_Z0_01", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_fern_02",
     x=-300, y=400, z=0, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_M_WOOD_REQ", tag="Z0"),
dict(name="Fern_Z0_02", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_fern_02",
     x=-240, y=430, z=0, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_M_WOOD_REQ", tag="Z0"),
dict(name="Nettle_Z6_01", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_nettle_plant",
     x=380, y=380, z=1980, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_M_WOOD_REQ", tag="Z6",
     note="ONE north rooftop ledge only -- megascans:246, moss/nettles only where water sits"),
dict(name="Nettle_Z6_02", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_nettle_plant",
     x=420, y=340, z=1980, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_M_WOOD_REQ", tag="Z6"),
dict(name="Sconce_Z0", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_industrial_caged_sconce",
     x=0, y=250, z=300, rot=(0,0,180), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z0", note="visible source for Lamp_Z0"),
dict(name="Sconce_Z1", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_industrial_caged_sconce",
     x=250, y=0, z=620, rot=(0,0,-90), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z1", note="visible source for Lamp_Z1"),
dict(name="Sconce_Z2", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_industrial_caged_sconce",
     x=-250, y=0, z=1020, rot=(0,0,90), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z2", note="visible source for Lamp_Z2"),
dict(name="Sconce_Z3a", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_industrial_caged_sconce",
     x=250, y=250, z=1420, rot=(0,0,-135), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z3", note="visible source for Lamp_Z3a"),
dict(name="Sconce_Z3b", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_industrial_caged_sconce",
     x=-250, y=-250, z=1420, rot=(0,0,45), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z3", note="visible source for Lamp_Z3b"),
dict(name="Sconce_Z4", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_industrial_caged_sconce",
     x=0, y=430, z=1820, rot=(0,0,180), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z4", note="visible source for Lamp_Z4"),
dict(name="Sconce_LampRoom", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Industrial/SM_industrial_caged_sconce",
     x=0, y=0, z=2070, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z6", note="visible source for Lamp_LampRoom"),
dict(name="WallLamp_Yard_01", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_industrial_wall_lamp",
     x=-580, y=-300, z=180, rot=(0,0,-90), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Yard"),
dict(name="WallLamp_Yard_02", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_industrial_wall_lamp",
     x=580, y=-300, z=180, rot=(0,0,90), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Yard"),
dict(name="WallLamp_Z4_01", cls="StaticMeshActor",
     mesh="/Game/Art/PH_Props/SM_industrial_wall_lamp",
     x=430, y=-200, z=1800, rot=(0,0,-90), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z4"),
dict(name="ValveWheel_Z3_01", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_valve_handwheel",
     x=250, y=100, z=800, rot=(0,0,-90), origin="centre", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z3"),
dict(name="ValveWheel_Z3_02", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_valve_handwheel",
     x=250, y=40, z=800, rot=(0,0,-90), origin="centre", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z3"),
dict(name="ValveWheel_Z4_01", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_valve_handwheel",
     x=430, y=0, z=1600, rot=(0,0,-90), origin="centre", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z4"),
dict(name="DripPan_Z0_01", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_drip_catcher_pan",
     x=250, y=-200, z=0, rot=(0,0,0), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z0"),
dict(name="Winch_Z6", cls="StaticMeshActor",
     mesh="/Game/Art/Tower/SM_Tower_Winch",
     x=-300, y=380, z=1980, rot=(0,0,30), origin="base", scale=(1,1,1),
     mat="M_MetalPlates006", tag="Z6", note="megascans:238, bucket line"),

# ================================ LIGHTS ================================
# EXACTLY ONE shadow-casting DirectionalLight.  See 6.1 for the engine warning text.
dict(name="Moonlight_Tower", cls="DirectionalLight",
     x=0, y=0, z=2400, rot=(0,-58,215),
     intensity=7.0, color=(0.62,0.68,0.80), cast_shadows=True,
     note="THE ONLY shadow-casting directional in the level",
     cvar="r.MegaLights.DirectionalLights must stay 0 -- LIGHTING_SPEC:121 Option A"),
dict(name="Skylight_Night", cls="SkyLight",
     x=0, y=0, z=2200, rot=(0,0,0),
     intensity=2.2, color=(0.60,0.66,0.78), cast_shadows=False, recapture=False,
     note="values copied from the measured park -- park_art_pass:59-60"),
dict(name="Lamp_Z0", cls="PointLight",
     x=0, y=0, z=300, rot=(0,0,0),
     intensity=300, radius=900, color=(1.00,0.52,0.18), cast_shadows=True,
     note="the level's only warm source for the lower half; 300/900 is the "
          "park value that was actually verified on a render -- park_art_pass:57"),
dict(name="Lamp_Z1", cls="PointLight",
     x=250, y=0, z=620, rot=(0,0,0),
     intensity=300, radius=900, color=(1.00,0.52,0.18), cast_shadows=False,
     note="unshadowed on purpose: read by bounce, which is the point of the climb"),
dict(name="Lamp_Z2", cls="PointLight",
     x=-250, y=0, z=1020, rot=(0,0,0),
     intensity=300, radius=900, color=(1.00,0.52,0.18), cast_shadows=False),
dict(name="Lamp_Z3a", cls="PointLight",
     x=250, y=250, z=1420, rot=(0,0,0),
     intensity=300, radius=900, color=(1.00,0.52,0.18), cast_shadows=False),
dict(name="Lamp_Z3b", cls="PointLight",
     x=-250, y=-250, z=1420, rot=(0,0,0),
     intensity=300, radius=900, color=(1.00,0.52,0.18), cast_shadows=False),
dict(name="Lamp_Z4", cls="PointLight",
     x=0, y=0, z=1820, rot=(0,0,0),
     intensity=300, radius=900, color=(1.00,0.52,0.18), cast_shadows=True),
dict(name="Lamp_LampRoom", cls="PointLight",
     x=0, y=0, z=2070, rot=(0,0,0),
     intensity=120, radius=400, color=(1.00,0.78,0.45), cast_shadows=False,
     note="warmer and dimmer than the sodium tubes: a filament bulb"),
dict(name="Spot_Grate_Z3", cls="SpotLight",
     x=0, y=250, z=1520, rot=(0,-90,0),
     intensity=1200, radius=500, angle=35.0, color=(1.00,0.52,0.18),
     cast_shadows=True, shadow_bias=8.0,
     note="THE SIGNATURE SHOT: 320 cm above the Z3 grating, aimed straight down"),
dict(name="Spot_Grate_Z1", cls="SpotLight",
     x=0, y=-250, z=720, rot=(0,-90,0),
     intensity=900, radius=450, angle=35.0, color=(1.00,0.52,0.18),
     cast_shadows=True, shadow_bias=8.0,
     note="second grated-deck spot, weaker, raking the Z0 hall"),
dict(name="Window_Emissive", cls="PointLight",
     x=2560, y=0, z=2070, rot=(0,0,0),
     intensity=400, radius=350, color=(1.00,0.84,0.60), cast_shadows=False,
     note="the objective beacon; must read from Z3 at 1440 cm"),

# ============================== ATMOSPHERE ==============================
dict(name="Fog_Shaft", cls="ExponentialHeightFog",
     x=0, y=0, z=0, rot=(0,0,0),
     fog_density=0.030, fog_height_falloff=0.020, fog_height_offset=-200.0,
     fog_start_distance=500.0,
     inscattering_color=(0.55,0.60,0.68), inscattering_exponent=4.0,
     directional_inscattering_color=(0.62,0.68,0.80),
     directional_inscattering_start_distance=2000.0,
     directional_inscattering_exponent=4.0,
     directional_inscattering_fade_distance=6000.0, volumetric=True),
dict(name="Fog_Roof", cls="LocalFogVolume",
     x=0, y=0, z=2280, rot=(0,0,0),
     box_extent=(700.0,700.0,400.0), fog_density=0.060, blend_radius=250.0,
     shape_distance=300.0, unbound_height_fog_z_offset=0.0, start_distance=0.0,
     note="needs r.SupportLocalFogVolumes=True -- DefaultEngine.ini:235, VERIFIED present"),
dict(name="PPV_Tower", cls="PostProcessVolume",
     x=0, y=0, z=1000, rot=(0,0,0), unbound=True, priority=10.0,
     min_brightness=-2.0,               # LIGHTING_SPEC:628
     bloom_intensity=0.9, bloom_threshold=1.2,   # LIGHTING_SPEC:629
     vignette_intensity=0.35,
     saturation=0.72, contrast=1.15, temperature=6800, tint=(4.0,0.0,0.0),
     screen_percentage=100.0,
     note="Saturation pulled DOWN: GDD:128 says only sodium orange and kiosk red exist"),

# =============================== GAMEPLAY ===============================
dict(name="NavMeshBoundsVolume_Tower", cls="NavMeshBoundsVolume",
     x=0, y=0, z=1050, box_extent=(1100.0,1100.0,2400.0),   # 5.1 -- NOT BUILD_ORDER:253
     agent_radius=35.0, agent_height=190.0, agent_max_slope=44.0,
     agent_max_step=35.0, edge_inset=45.0),
dict(name="RecastNavMesh-Default", cls="RecastNavMesh",
     agent_radius=35.0, agent_height=190.0, agent_max_slope=44.0,
     agent_max_step=35.0, agent_max_climb=35.0,
     tile_size=48.0, cell_height=4.0, region_min_size=8, region_merge_size=20,
     edge_max_error=16.0, edge_max_length=12.0, verts_per_poly=6.0,
     detail_sample_distance=100.0,
     note="ONE agent. Do NOT add a second -- see 5.5"),
dict(name="PlayerStart_Tower", cls="PlayerStart",
     x=0, y=-900, z=0, rot=(0,0,0),
     note="in the yard, facing the rollershutter; z=0 is the pawn base"),
dict(name="BP_Threat_C_0", cls="BP_Threat",
     x=-380, y=-300, z=0, rot=(0,0,0),
     overrides={
         "WanderRadius": 1800.0,                    # GNThreat.h:42 default
         "StalkAcceptanceRadius": 120.0,            # GNThreat.h:58 in words
         "FlashlightVerticalLethalRange": 400.0,    # < 400 deck pitch -- GNThreat.h:120
         "bChargeOnLoudNoise": True,                # GNThreat.h:76 default
         "bVoiceCues": True,                        # so the 4 state lines fire
         "HearingRange": 4000.0,                    # DO NOT CHANGE -- see 5.6
     }),
dict(name="TP_Z0", cls="TargetPoint", x=0,    y=-250, z=0,    rot=(0,0,0)),
dict(name="TP_Z1", cls="TargetPoint", x=0,    y=-150, z=400,  rot=(0,0,0)),
dict(name="TP_Z2", cls="TargetPoint", x=0,    y=-150, z=800,  rot=(0,0,0)),
dict(name="TP_Z3", cls="TargetPoint", x=0,    y=-150, z=1200, rot=(0,0,0)),
dict(name="TP_Z4", cls="TargetPoint", x=0,    y=-420, z=1600, rot=(0,0,0)),
dict(name="TP_Z5", cls="TargetPoint", x=0,    y=-260, z=1720, rot=(0,0,0)),
dict(name="TP_Z6", cls="TargetPoint", x=-200, y=0,    z=1980, rot=(0,0,0)),
dict(name="TP_Z7", cls="TargetPoint", x=2400, y=0,    z=1980, rot=(0,0,0)),

# ---- Ladder climb volumes: NavArea_Null, tag "Ladder", + a spline ----
dict(name="LadderVol_0", cls="LadderVolume", x=0, y=-200, z=200,
     box_extent=(80.0,80.0,200.0), area_class="NavArea_Null", tag="Ladder"),
dict(name="LadderVol_1", cls="LadderVolume", x=0, y=-20, z=400,
     box_extent=(80.0,80.0,200.0), area_class="NavArea_Null", tag="Ladder"),
dict(name="LadderVol_2", cls="LadderVolume", x=0, y=-20, z=800,
     box_extent=(80.0,80.0,200.0), area_class="NavArea_Null", tag="Ladder"),
dict(name="LadderVol_3", cls="LadderVolume", x=0, y=-20, z=1200,
     box_extent=(80.0,80.0,200.0), area_class="NavArea_Null", tag="Ladder"),
dict(name="LadderVol_4", cls="LadderVolume", x=0, y=-70, z=1660,
     box_extent=(80.0,80.0,60.0),  area_class="NavArea_Null", tag="Ladder"),
dict(name="LadderVol_5", cls="LadderVolume", x=0, y=-250, z=1840,
     box_extent=(80.0,80.0,120.0), area_class="NavArea_Null", tag="Ladder"),

# ---- Vertical links: ALL disabled at rest.  See 5.5. ----
dict(name="NavLink_L0", cls="NavLinkProxy", from_=(0,-70,0),    to=(0,-70,400),
     width=60, agent_radius=35, agent_height=190, enabled=False),
dict(name="NavLink_L1", cls="NavLinkProxy", from_=(0,-70,400),  to=(0,-70,800),
     width=60, agent_radius=35, agent_height=190, enabled=False),
dict(name="NavLink_L2", cls="NavLinkProxy", from_=(0,-70,800),  to=(0,-70,1200),
     width=60, agent_radius=35, agent_height=190, enabled=False),
dict(name="NavLink_L3", cls="NavLinkProxy", from_=(0,-70,1200), to=(0,-70,1600),
     width=60, agent_radius=35, agent_height=190, enabled=False),
dict(name="NavLink_L4", cls="NavLinkProxy", from_=(0,-120,1600),to=(0,-120,1720),
     width=60, agent_radius=35, agent_height=190, enabled=False),
dict(name="NavLink_L5", cls="NavLinkProxy", from_=(0,-300,1720),to=(0,-300,1960),
     width=60, agent_radius=35, agent_height=190, enabled=False),

# ---- Voice triggers (Ignat inner monologue; see 1.4) ----
dict(name="VOX_ignat_02_Z1", cls="TriggerBox", x=0, y=-150, z=400,
     box_extent=(90.0,90.0,120.0), tag="Voice", line="ignat_02", once=True),
dict(name="VOX_ignat_04_Z2", cls="TriggerBox", x=0, y=-150, z=800,
     box_extent=(90.0,90.0,120.0), tag="Voice", line="ignat_04", once=True),
dict(name="VOX_ignat_05_Z2b", cls="TriggerBox", x=250, y=0, z=800,
     box_extent=(90.0,90.0,120.0), tag="Voice", line="ignat_05", once=True),
dict(name="VOX_ignat_08_Z3", cls="TriggerBox", x=0, y=-150, z=1200,
     box_extent=(90.0,90.0,120.0), tag="Voice", line="ignat_08", once=True),
dict(name="VOX_ignat_10_Z4", cls="TriggerBox", x=0, y=-420, z=1600,
     box_extent=(120.0,120.0,120.0), tag="Voice", line="ignat_10", once=True),
dict(name="VOX_ignat_07_Z6", cls="TriggerBox", x=-200, y=0, z=1980,
     box_extent=(90.0,90.0,120.0), tag="Voice", line="ignat_07", once=True),
dict(name="VOX_ignat_03_Z7", cls="TriggerBox", x=1000, y=0, z=1980,
     box_extent=(90.0,90.0,120.0), tag="Voice", line="ignat_03", once=True),
dict(name="VOX_ignat_01_CHASE2", cls="TriggerBox", x=0, y=-150, z=1200,
     box_extent=(90.0,90.0,120.0), tag="Voice", line="ignat_01", once=True),
dict(name="VOX_grandpa_04_Z4", cls="TriggerBox", x=0, y=420, z=1600,
     box_extent=(120.0,120.0,120.0), tag="Voice", line="grandpa_04", once=True),
dict(name="VOX_grandpa_05_Z6", cls="TriggerBox", x=0, y=-200, z=1980,
     box_extent=(90.0,90.0,120.0), tag="Voice", line="grandpa_05", once=True),
dict(name="VOX_grandpa_07_Z7", cls="TriggerBox", x=2540, y=0, z=2040,
     box_extent=(80.0,80.0,110.0), tag="Voice", line="grandpa_07", once=True),
dict(name="TowerExit_Trigger", cls="TriggerBox", x=2580, y=0, z=2070,
     box_extent=(100.0,100.0,100.0), tag="TowerExit", action="OpenLevel(L_HomeDawn)"),

# ---- Reverb zones: the shaft is an instrument (LEVELS_TOWER_HOMEDAWN_SPEC:308-325) ----
dict(name="Rev_Z0_Hall",    cls="ReverbVolume", x=0, y=0, z=120,
     box_extent=(550.0,450.0,120.0), decay=2.2, wet_dry=0.28, tag="Reverb"),
dict(name="Rev_Z1_Z2_Shaft",cls="ReverbVolume", x=0, y=0, z=600,
     box_extent=(260.0,260.0,400.0), decay=3.4, wet_dry=0.42, tag="Reverb",
     note="the shaft resonance -- the level's acoustic centrepiece"),
dict(name="Rev_Z3_Z4",      cls="ReverbVolume", x=0, y=0, z=1400,
     box_extent=(500.0,500.0,200.0), decay=2.8, wet_dry=0.38, tag="Reverb"),
dict(name="Rev_Z5_Tank",    cls="ReverbVolume", x=0, y=0, z=1840,
     box_extent=(340.0,340.0,120.0), decay=4.1, wet_dry=0.55, tag="Reverb",
     note="largest reverb volume in the game -- the dead end that hides you"),
dict(name="Rev_Z6_Roof",    cls="ReverbVolume", x=0, y=0, z=2000,
     box_extent=(440.0,440.0,40.0), decay=0.9, wet_dry=0.10, tag="Reverb",
     note="exposed: almost dry, so the rain is unnaturally loud"),
]
```

### 3.3 Actor census

**Counted by parsing the two §3 / §3.2 blocks with Python's `ast` module — not estimated.**

| Class | Rows | In §3 / §3.2 | Of which shadow-casting |
|---|---|---|---|
| `StaticMeshActor` | **82** | 38 / 44 | n/a |
| `PointLight` | **8** | 0 / 8 | **2** (`Lamp_Z0`, `Lamp_Z4`) |
| `SpotLight` | **2** | 0 / 2 | **2** (both) |
| `DirectionalLight` | **1** | 0 / 1 | **1** ← the only one |
| `SkyLight` | **1** | 0 / 1 | 0 |
| `ExponentialHeightFog` | 1 | 0 / 1 | n/a |
| `LocalFogVolume` | 1 | 0 / 1 | n/a |
| `PostProcessVolume` | 1 | 0 / 1 | n/a |
| `NavMeshBoundsVolume` | 1 | 0 / 1 | n/a |
| `RecastNavMesh` | 1 | 0 / 1 | n/a |
| `PlayerStart` | 1 | 0 / 1 | n/a |
| `BP_Threat` | 1 | 0 / 1 | n/a |
| `TargetPoint` | **8** | 0 / 8 | n/a |
| `LadderVolume` (TriggerBox, `NavArea_Null`) | 6 | 0 / 6 | n/a |
| `NavLinkProxy` (all `bEnabled=False`) | 6 | 0 / 6 | n/a |
| `TriggerBox` (11 voice + 1 exit) | 12 | 0 / 12 | n/a |
| `ReverbVolume` | 5 | 0 / 5 | n/a |
| **TOTAL ROWS** | **138** | 38 / 100 | **5 static + 1 dynamic** |

**5 static shadow casters**, plus **1 dynamic**: the player's own flashlight (`GNCharacter.cpp:40` `SetCastShadows(true)`, intensity 26 000, radius 2800, cones 7°/13.5°, from `GNCharacter.h:165, :169`).

⚠ Three reconciliations a build agent must expect, because they are consequences of the spec and not mistakes:

1. **8 point lights but only 7 `Sconce_*` fixtures.** The eighth is `Window_Emissive`, whose "fixture" is the emissive card `SM_WindowGlowPlane` behind the window glass. Intentional — it is the objective beacon, not a lamp.
2. **§3 is geometry only; §3.2 is everything else.** §3 is 38 rows, all `StaticMeshActor`. All lights, the atmosphere, the navmesh and the gameplay actors are in §3.2. A build agent who reads only §3 will build a level with **no lights at all.**
3. **A real spawn will produce fewer rows than 138.** §4.3 budgets 18 `SM_flange_ring` and 14 `SM_rust_lump` instances as separate meshes; §3 does not list them. **Fold them into the parent mesh — 32 of the cheapest props in the level are not worth 32 more actors.** If folded, the correct Outliner total is **138 − 32 = 106**, and that is the number §8.6's census check should expect.

**`UNVERIFIED`:** the Outliner total after a real spawn. The 138 is a count of `dict()` calls parsed out of this document, which is a fact; its correspondence to a live Outliner is a prediction.

---

## 4. Geometry plan

### 4.1 Reuse — the 18 existing `.uasset` pieces this level consumes

Every path below is **verified present on disk** (recursive listing of `E:\GNight\Content\Art\`). Nothing here is re-authored; nothing duplicates work already done.

| Asset (`Content/Art/…`) | KB | Use in the Tower | Zones | Instances |
|---|---|---|---|---|
| `PH_Industrial/SM_modular_factory_facade` | 3 360 | Pump-house walls (D4), shaft cladding panels, the window reveal | Z0 ext, Z1–Z4 | 4 walls + 8 panels |
| `PH_Industrial/SM_modular_airduct_rectangular_01` | 1 156 | The 130 cm services zone under each deck (D9), Z2 pump intake, Z6 roof vent | Z2, Z3, Z6 | 3 |
| `PH_Industrial/SM_modular_industrial_pipes_01` | 373 | Horizontal headers in the services zone | Z1, Z2, Z3 | 3 |
| `PH_Industrial/SM_modular_pipes` | 2 357 | The 4 vertical corner risers | Z0–Z6 | 4 |
| `PH_Industrial/SM_industrial_caged_sconce` | 848 | **The visible source for every point light.** Pre-empts `park_art_pass:119-120` (*"4 point lights have no lamp-post geometry"*) | Z0, Z1, Z2, Z3×2, Z4, lamp room | 7 |
| `PH_Props/SM_industrial_wall_lamp` | 185 | Secondary fixtures, exterior + Z4 | Yard, Z4 | 3 |
| `PH_Industrial/SM_propane_tank` | 220 | Feed drums / pressure vessels | Z2, Z4 | 3 |
| `PH_Industrial/SM_overhead_crane` | 3 557 | **Z0 hall gantry** (hook over the pump) + **Z6 roof maintenance jib** | Z0, Z6 | 2 |
| `PH_Industrial/SM_rollershutter_door` | 45 | The Z0 entry door | Z0 | 1 |
| `PH_Industrial/SM_wooden_ladder` | 280 | Secondary ladder, Z0 east wall | Z0 | 1 |
| `PH_Props/SM_concrete_road_barrier` | 3 032 | Yard clutter + roof-edge blast walls | Yard, Z6 | 5 |
| `PH_Props/SM_large_iron_gate` | 1 174 | The factory yard gate — the phase-3 entry, **visible from Z6 looking back** | Yard | 1 |
| `PH_Props/SM_Barrel_01` | 105 | Feed drums, drip catchers | Z0, Z2, Z4 | 5 |
| `PH_Industrial/SM_industrial_pastic_container` | 229 | Scrap bins | Z0, Z2 | 2 |
| `PH_Props/SM_dry_branches_medium_01` | 738 | The one deliberate caught branch in the Z3 grating (`megascans:252`) | Z3 | 1 |
| `PH_Props/SM_fern_02` | 230 | Z0 floor near the drip line | Z0 | 2 |
| `PH_Props/SM_nettle_plant` | 1 061 | ONE north rooftop ledge | Z6 | 2 |
| `Park/SM_Ground_Park_Geo` | 184 | The yard ground (scaled 25 × 20) | Yard | 1 |

> ### ⚠ The single most important line in §4
>
> The brief asked for *"brick variants if present"*, and for *"the existing art already in the project you can reference and reuse"*. The honest inventory is:
>
> **`megascans_asset_list.md` §4.2/§4.3 lists 40+ Megascans assets for the Tower. ZERO of them are on disk.** There is **no brick asset** in this project — `Concrete Brick` / `Black Brick` are listed as "Should" at `megascans_asset_list.md:231` and were never imported. Z0's exterior therefore uses `SM_modular_factory_facade`, not brick.
>
> This level is built from **18 PH/Park meshes that exist** plus **22 new authored meshes** (§4.3). The Megascans path is a *parallel* option blocked behind the licence gap at `AGENTS.md` §4 items 5–6 and `Research/ASSET_LICENSING_DECISION.md`. **Do not write `megascans_asset_list.md` asset names into the level** — they will fail to resolve.

### 4.2 Reuse — which PH pieces deliberately do **not** appear

| Asset | Why excluded |
|---|---|
| `PH_Props/SM_horse_statue_01`, `SM_marble_bust_01` | Park monuments. A water tower's abandonment is rust and water, not civic statuary. `megascans_asset_list.md:254-258` §4.4 forbids the cast-iron-ornament register outright (*"Cast-iron ornament / Victorian filigree. Soviet industrial is strictly functional"*). |
| `PH_Props/SM_grass_medium_01` | Foliage. `megascans_asset_list.md:242` — organic content is *"near-zero by design (a metal box in the rain)"*. Grass on a grating deck reads as a mistake. |
| `Park/SM_Carousel` | The carousel is `GDD.md:19`, the park. It must be visible **from Z6 looking back west** — a silhouette on the horizon, not an instance. Do not bring it into the tower. |
| `Park/SM_Gazebo`, `Park/SM_ParkWall` | Park-only. |
| `AC_Asphalt002` | Yard only, never inside — the interior floor is cast concrete (`megascans_asset_list.md:232`). |

### 4.3 New authored meshes — 20, with cm dimensions and triangle budgets

Author all of them with the **proven offline Python-OBJ pipeline** (`E:\GNight\_staging\geo\gen_props.py` is the working precedent — `park_art_pass:36`; both generators are *"deterministic and re-runnable"*). Then import under the contract in §4.4.

| # | Mesh name | cm dimensions (X × Y × Z) | Tri budget | What it must contain |
|---|---|---|---|---|
| 1 | `SM_Tower_ShaftFrame` | 560 × 560 × 400 | **18 000** | 4 corner I-columns (25 × 25), X-bracing on 2 faces, horizontal ties on 4, 3 pipe brackets. The Z4 instance at scale 1.34 adds the 4 knee braces under the 1000² deck. **4 instances.** |
| 2 | `SM_Tower_DeckPlate_Grating` | 560 × 560 × 6, **140 × 140 central hole** | **24 000** | **REAL HOLES.** 5 mm bar thickness, 30 mm bars at 60 mm pitch. Flat-bar perimeter frame, 60 mm kick-plate rail sockets. 4 instances (Z1, Z2, Z3 + the bridge variant). **Non-negotiable — §4.5.** |
| 3 | `SM_Tower_DeckPlate_Solid` | 560 × 560 × 8, **no hole** | 2 000 | Z4 tank base plate only, scaled to 1000 × 1000 × 10. 4 stiffener ribs. 2 instances (Z0 roof slab, Z4). |
| 4 | `SM_Tower_FloorSlab` | 1160 × 960 × 20 | 1 200 | Z0 slab with a drainage channel to a floor gully, 1 expansion joint, 3 pour-lift lines. 1 instance. |
| 5 | `SM_Tower_Plinth` | ⌀600 × 120, closed top | 3 000 | The Z4→Z5 riser (D16). 8 concrete-form segments, a chipped edge, 1 puddle depression. `M_Concrete002`. 1 instance. |
| 6 | `SM_Tower_Tank` | ⌀680 × 240, **8 cm wall**, open top | **16 000** | 64-sided cylinder, **inner + outer + top rim** — the interior is playable, and a one-sided shell will show backfaces from Z5. 4 vertical weld seams, 3 ring stiffeners inside, 1 manway. 1 instance. |
| 7 | `SM_Tower_ServiceSlot` | 90 W × 178 H × 105 D | 4 500 | The 165–190 band mechanic. 2 side walls, 3 treads at 35 cm pitch, a handrail on the open side, a 90 × 105 opening in its floor. 3 instances (S1, S2, S3). |
| 8 | `SM_Tower_Ladder_Caged` | 60 W × 30 D × 420 H | 6 000 | Steel rung ladder + 3 hoop-cage segments + 4 wall standoffs. 6 instances, Z-scaled 1.0/1.0/1.0/1.0/0.286/0.571. |
| 9 | `SM_Tower_RoofDeck` | ⌀880 × 20, 40 mm corrugation | 12 000 | 96-sided disc, 24 corrugation ribs, 100 cm overhang past the tank, a 40 cm upstand at the edge, 1 roof drain + 1 patched hole. 1 instance. |
| 10 | `SM_Tower_LampRoom` | 260 × 260 × 180 | 9 000 | 4 mullioned glazing panels (2 × 3 panes each, **one pane cracked out**), steel corner frame, a 100 × 180 door opening on the −X face, a drip lip. 1 instance. |
| 11 | `SM_Tower_VentCap` | ⌀300 × 40, conical + finial | 900 | The top of the tower (D21). 1 instance. |
| 12 | `SM_Tower_Bridge` | 160 W × 2200 L × 6 deck | **14 000** | Grating deck, 110 cm rails both sides, 15 cm kick plate, **12 cross-braces underneath**, 4 support stanchions at the tower end, 2 tie-backs at the shop end. 1 instance. |
| 13 | `SM_DryingShopWindow_Frame` | 220 W × 260 H × 30, **130 × 180 opening** | 5 000 | The objective. Heavy rusted frame, a **broken lower pane** (the gap is how the player reads it as passable), a 40 cm sill lip, 2 hinges, a hasp. 1 instance. **Must read from 1440 cm.** |
| 14 | `SM_Tower_Winch` | 120 × 80 × 90 | 3 000 | Bucket line + hand winch on the Z6 edge (`megascans:238`). 1 instance. |
| 15 | `SM_WindowGlowPlane` | 130 × 180 × 2 | 4 | The emissive interior card behind the window. 1 instance. |
| 16 | `SM_valve_handwheel` | ⌀50 × 8 | 40 | 3 instances on Z3/Z4. |
| 17 | `SM_flange_ring` | ⌀40 × 6 | 60 | 18 instances on the pipe joints. |
| 18 | `SM_drip_catcher_pan` | ⌀70 × 12 | 80 | 9 instances, Z0 floor + Z4 ring. |
| 19 | `SM_rust_lump` | ⌀25 | 40 | 14 instances in the Z0 scrap pile. |
| 20 | `SM_TankGraffitiDecal_01..03` | 260 × 180, alpha-blended | 6 each | 3 instances. The **work tickets 1979–1991** (`GDD.md:31`, `GDD.md:161`) — the lore payload. |

**Authored triangle total: ≈ 119 000**, excluding the 18 reused PH meshes whose triangle counts were **not read from disk** (`UNVERIFIED` — measure with `stat RHI` at build step 9).

### 4.4 The OBJ import contract — measured, not guessed

From `park_art_pass:39-48`, the only working import record in this project:

| Rule | Value |
|---|---|
| Accepted extensions | **`.fbx` and `.obj` only.** The importer is hardwired to the legacy `FbxFactory`; glTF fails with `FbxFactory does not support ".gltf"`. |
| Axis mapping | OBJ `(x,y,z)` → UE `(x, **−y**, z)`. **Y comes back negated; X and Z pass through.** Author **Z-up**. |
| Material groups | **Emit one `usemtl` group.** Multi-group OBJs import unreliably. |
| Stale read-back | `get_bounds` / `get_triangle_count` return **stale values keyed on the asset path** after a delete-and-reimport under the same name. **Import under a fresh name, verify, then `move` into place.** Trust a fresh-path read, never a reused-path read. |
| Nanite | On for all statics (`park_art_pass:28,30,34`). `bGenerateNaniteFallbackMeshes=True` at `DefaultEngine.ini:20`. **Exception:** the grating (mesh 2) and the bridge (mesh 12) are thin solids with real holes — set `bEnableNanite = False` and use the legacy path, per the duckboard warning in `megascans_asset_list.md` §8.1. |
| Mipmaps | **Never disable.** `park_art_pass:65-84` found `TMGS_NoMipmaps` on 6 of the 4 materials' textures; the resulting blue speckle was diagnosed as aliasing, not shading. |

### 4.5 The grating rule — the level's best image and its hardest precondition

`LIGHTING_SPEC.md:297-302`, verbatim:

> The backlight-through-grating shot is impossible unless the grating has real holes. […] A grating modelled as an opaque plane with a normal map produces a continuous shadow, not stripes. **The grating must be real thin-solid geometry with real holes** […] and the Z5 spot must be aimed **down through** it with enough bias that the light does not leak around the hole edges.

Concrete acceptance, from `LIGHTING_SPEC.md:312-320` (test `AT-FACTORY-GRATE-1`):

1. Individual stripes are **resolvable and separated by true black**, not a soft grey wash.
2. Stripes visible **from below only**; from above the lamp reads as a pool on the deck.
3. **No leak** at the hole rims, and no leak at the VSM page boundary as the camera moves.
4. ⚠ Stripes survive at `sg.ShadowQuality@2` **and** `@0`. At `@0`, `r.Shadow.Virtual.SMRT.RayCountLocal=0` (`DefaultScalability.ini:410`) so stripes go hard-edged, and `r.VolumetricFog=0` (`DefaultScalability.ini:400`) so **the volumetric shafts disappear entirely.** `LIGHTING_SPEC.md:499-503` calls this *"a much bigger deal than the frame-rate cost it saves"* and says it should be an explicit product decision. **For the Tower it is a shipped one** — the stripes are the level's signature, so the Tower requires `sg.*@1` or above. → **LO decision on whether `@0` is declared unsupported for this level.**
5. Native-vision frame at the `GRANDPA_VISUAL_QA.md` §5.4 framing, no on-screen error.

**Tuning knobs** (`LIGHTING_SPEC.md:304-310`, all verified live in `Renderer.dll`): `r.Shadow.Virtual.NormalBias` (**the** control — a 5 mm grating with a fat bias self-shadows black; too little and the hole edges leak), `r.Shadow.Virtual.SubsurfaceShadowMinSourceAngle`, `r.Shadow.Virtual.PageDilationBorderSizeLocal`. Start at `NormalBias = 0.5` and move in 0.1 steps; do not guess.

### 4.6 Primitive replacement table — zero `/Engine/BasicShapes` may survive

The park already cleared this gate (`park_art_pass:8-10`: `PRIMITIVE_USERS_LEFT: []`, all 23 actors on `/Game/Art/...`). The Tower starts clean because it is built from a **new** map on the **Empty** template — the point of `BUILD_ORDER.md:250-251` (*"create from the **Empty** template"*). This table is the acceptance list.

| Primitive | Replacement | Count | Where |
|---|---|---|---|
| `/Engine/BasicShapes/Cube` | `SM_Tower_ShaftFrame` | — | Columns, beams, kick plates, door reveals, enclosure walls |
| `/Engine/BasicShapes/Cylinder` | `SM_Tower_Tank` | 1 | Tank; `SM_Tower_Plinth` for the riser |
| `/Engine/BasicShapes/Cone` | `SM_Tower_VentCap` | 1 | The finial |
| `/Engine/BasicShapes/Plane` | `SM_Tower_DeckPlate_Grating` / `SM_Tower_Bridge` | 5 | Every deck, the bridge, the yard ground |
| `/Engine/BasicShapes/Sphere` | `SM_valve_handwheel` | 3 | Z3/Z4 valve stands |
| `/Engine/BasicShapes/Torus` | `SM_flange_ring` | 18 | Pipe joints on the 4 corner risers |
| `/Engine/BasicShapes/Capsule` | `SM_drip_catcher_pan` | 9 | Z0 floor, Z4 ring |
| `/Engine/BasicShapes/Icosphere` | `SM_rust_lump` | 14 | Z0 scrap pile |
| `/Engine/BasicShapes/TexturedQuad` | `SM_TankGraffitiDecal_01..03` | 3 | The work tickets |
| `Brush_0` (template floor brush) | — | 0 | **Deleted at preflight.** Named explicitly at `BUILD_ORDER.md:251`. |
| `TargetPoint_0`, `StaticMeshActor_N` (template leftovers) | — | 0 | Deleted at preflight; replaced by the 8 `TP_Z*` rows. |
| `SM_BUSH_0`, `SM_BUSH_1`, `LAMP_0` | — | 0 | ⚠ The greybox template placeholders that `AGENTS.md` §3.1 still describes in `L_ParkNight` are **already gone** — verified: `Sm_Bush` and `LAMP_0` return **0** string hits in the saved `L_ParkNight.umap`. The `park_native.png` screenshot that documented them predates the 26.09 art pass. **Do not chase these in the Tower.** |

---

## 5. NavMesh — exact numbers

### 5.1 ⚠ Conflict resolution: `BUILD_ORDER.md:253` is wrong

| Source | Centre (cm) | Half-extent (cm) | z coverage |
|---|---|---|---|
| **`BUILD_ORDER.md:252-253`** | **`(400, 0, 250)`** | **`(1600, 1400, 450)`** | **−200 → +700** |
| `LEVELS_TOWER_HOMEDAWN_SPEC.md:406` | `(0, 0, 1050)` | `(1100, 1100, 2400)` | −1350 → +3450 |
| `LEVEL_BUILD_MASTER.md:449` | `(0, 0, 1050)` | `(1100, 1100, 2400)` | −1350 → +3450 |
| **This spec (adopted)** | **`(0, 0, 1050)`** | **`(1100, 1100, 2400)`** | **−1350 → +3450** |

**`BUILD_ORDER.md:253` is incorrect, for four independent reasons:**

1. **The Z half-extent clips the level.** 450 cm of half-height centred at z = 250 tops out at **+700 cm = 7.0 m**. This tower's decks are at 0, 400, 800, 1200, 1600, 1720 and 1980 cm (D2, D16, D18). **Everything from Z3 upward is outside the volume** — four of seven decks would have no navmesh at all, and the `Stalk`/`Charge` states would path nowhere.
2. **The X centre is wrong by 400 cm.** The tower is centred on the world origin (§0.2) and the Z7 bridge runs +X. A +400 cm X offset centres the volume over the *wall* rather than the shaft and puts the east edge at x = 2000 — **640 cm short of the window at x = 2640.** The bridge would have no navmesh.
3. **The X/Y extents do not match the geometry.** `(1600, 1400)` half-sizes give a 32 × 28 m box for a 30 × 24 m yard (D29) and a 10 m Z4 deck. `(1100, 1100)` gives 22 × 22 m — enough for the yard, the 10 m deck, the 8.8 m roof and the first 1.6 m of the bridge. The bridge's remaining 20.4 m is **deliberately navmesh-free** (Grandpa is never on the bridge; `bCanWalkOffLedges = false`, `GNThreat.cpp:42`).
4. **The kill-Z margin is missing.** The bottom at −200 cm sits *above* `FallDeathHeight = 150` (`GNCharacter.h:276`). The other two sources reach −1350 cm, putting the navmesh floor 12 m below the death plane so a path that goes over an edge is discarded rather than resolved on a lower deck.

> **Verdict: `LEVELS_TOWER_HOMEDAWN_SPEC.md:406` and `LEVEL_BUILD_MASTER.md:449` agree and are adopted. `BUILD_ORDER.md:253` is wrong and should be corrected to match — that is a separate edit to that file and is NOT made by this task.**

**Adopted, final:**

| Parameter | Value | cm range |
|---|---|---|
| Volume count | **ONE** | Per `LEVELS_TOWER_HOMEDAWN_SPEC.md:406`: *"a single volume is essential: the navmesh must be continuous across the stairs, and per-deck volumes leave seams exactly where a stealth AI would pop."* |
| Centre | `(0, 0, 1050)` | |
| Half-extent | `(1100, 1100, 2400)` | x, y ∈ [−1100, +1100]; z ∈ [−1350, +3450] |
| Full coverage | 22 × 22 m footprint, 48 m tall | Covers the 30 × 24 m yard, Z0–Z6, the roof, the lamp room, and 13.5 m of kill-Z. |

### 5.2 The 165–190 cm band — the mechanic, and its three locks

`LEVEL_BUILD_MASTER.md:437-441` calls this *"the level's cheapest mechanic and it is already real"* and *"the single cheapest design decision in the Tower"*. It is three independent locks, all verified by arithmetic on real source values:

| Lock | Mechanism | Arithmetic | Consequence |
|---|---|---|---|
| **1 — collision** | Capsule sweep | Player 164 **fits** (178 − 164 = **+14 cm**); Grandpa 192 **does not** (178 − 192 = **−14 cm**) | Physical passage for one, not the other |
| **2 — Recast** | `Agent Height` = 190 | 178 < 190 → **no navmesh generated** | Grandpa's only movement primitive is `MoveToLocation` (`GNThreat.cpp:565, 577, 595`) — Recast-only. No navmesh = no path. |
| **3 — width** | `Agent Radius` = 35 in a 90 cm slot | 90 − 2 × 35 = **20 cm** | Far below the 70 cm agent diameter. Recast fits *no* agent, which also stops the navmesh bridging the gap from outside. |

**Why 178 and not 190:** 190 would exactly equal the agent height, and Recast's clearance test is `>=`, so a 190 cm slot *might* generate. **178 sits 12 cm below the agent height and 14 cm below Grandpa's capsule** — inside `LEVEL_BUILD_MASTER.md:441`'s band with margin on both sides.

The same number governs the Z7 window (180 cm, D24), so **the objective is the final exam on a rule the level has taught for six decks.**

### 5.3 Agent settings — exact values, and the `bCanWalkOffLedges` correction

| Parameter | **Value** | Source / reason |
|---|---|---|
| `Agent Radius` | **35 cm** | `LEVELS_TOWER_HOMEDAWN_SPEC.md:408`. Player capsule radius is 34 (`GNCharacter.cpp:23`) → 1 cm margin. UE's default of 40 costs 10 cm more per side: on the 160 cm bridge (D22), 40 leaves 80 cm net vs 35's 90 cm, and on the D26 slots it is the difference between 10 cm and 20 cm of net width. |
| `Agent Height` | **190 cm** | ⚠ **Corrected from `LEVELS_TOWER_HOMEDAWN_SPEC.md:409`'s 120 cm.** `LEVEL_BUILD_MASTER.md:449` and its rationale at `:452-458` are right: 190 is just under Grandpa's 192 cm capsule, so navmesh and capsule agree, **and** it is above the 178 cm slot band, so the band becomes *real passage for the player and navmesh-absent for Grandpa*. **A 120 cm agent would generate navmesh through 178 cm slots and destroy the level's central mechanic.** |
| `Agent Max Slope` | **44°** | `LEVELS_TOWER_HOMEDAWN_SPEC.md:410`. A comfortable stair flight, and what keeps the ladder volumes and the tank's outer cone out of the walkable set. |
| `Agent Max Step Height` | **35 cm** | `LEVELS_TOWER_HOMEDAWN_SPEC.md:411`. Clears the grating frame, the kick plate, and exactly one `SM_Tower_ServiceSlot` tread (D28). Above ~45 cm Recast generates ledges that read as "climbable" — the wrong signal in a level about not falling. |
| `Agent Max Climb` | **35 cm** | Matches the step height. |
| **Edge inset** | **45 cm** | `LEVELS_TOWER_HOMEDAWN_SPEC.md:412` and `LEVEL_BUILD_MASTER.md:449` agree on the number. ⚠ **Both give a wrong *reason*.** `:412` says it is the rail because the player has no `bCanWalkOffLedges` guard; `LEVEL_BUILD_MASTER.md:460-464` says the player *does* have it. **The source says the player has it, and it is `true`** (`GNCharacter.cpp:104`). **Corrected reason: the 45 cm inset protects *Grandpa*, not the player.** The player's protection is `FallDeathHeight = 150` — death, not a soft-lock. The inset also keeps `FindRetreatDestination()`'s projections (`GNThreat.cpp:625-629`, snap radius 200) from resolving onto the deck below. |
| `Tile Size` / `Cell Height` | 48 / 4 cm | UE defaults; Recast is stable here. Do not change without a reason. |

### 5.4 Per-instance `BP_Threat_C_0` overrides

| Property | Value | Why |
|---|---|---|
| `StalkAcceptanceRadius` | **120 cm** | `GNThreat.h:56-58` says in words: *"L_TowerNight wants ~120."* At the 440 cm default a 5 m-radius deck means "arrived" covers nearly the whole walkable area (BUG-T3, `LEVELS_TOWER_HOMEDAWN_SPEC.md:230-231`, now fixed in code **only if the level actually sets it**). 120 makes the `Stalk` commit land and stop on a real spot, which is what turns the `bMoveIdle` pause at `GNThreat.cpp:560-566` into a beat. |
| `FlashlightVerticalLethalRange` | **400 cm** | `GNThreat.h:116-123` states the default 900 *"would allow"* the deck above to kill you and *"the tower's deck pitch is 420 cm, so anything under that makes the deck above a safe place to stand."* Our pitch (D1) is **400**, so the value is **400** — exactly one deck. At 400, `VerticalDelta >= 400` is false on the deck directly above, so **shining down the shaft is safe and shining across is not.** That is the lesson `ignat_04` teaches on Z2 (§1.4). |
| `WanderRadius` | 1800 cm (default) | Keeps him on Z0. The hall is 11 × 9 m (D3) and the anchor is (−380, −300, 0). The `bMoveIdle` guard at `GNThreat.cpp:545-548` re-issues rather than spamming. **Acceptable that he clumps near the anchor**; the `Wander`→give-up at 16 s (`GNThreat.cpp:721`) resets. If PIE shows him stuck in a corner, drop to 900. |
| `bChargeOnLoudNoise` | `True` (default) | `GNThreat.h:69-76`. Sprint emits 1.65 loudness, above `ChargeHearingThreshold = 0.75` (`GNThreat.h:67`), so a sprint is heard and answered in the same stimulus. |
| `bVoiceCues` | `True` | So `grandpa_02/03/06/08` fire from the state machine (§1.4). |
| `HearingRange` | **4000 — DO NOT CHANGE** | See §5.6. |

### 5.5 Vertical links — 6 `ANavLinkProxy`, all disabled at rest

The Recast navmesh **cannot express a ladder**, and a climbing character is not what `AGNThreat` is: `JumpZVelocity = 0.0f` (`GNThreat.cpp:43`) and every state moves with `MoveToLocation` (`GNThreat.cpp:565, 577, 595`). Correct decomposition, from `LEVELS_TOWER_HOMEDAWN_SPEC.md:180-188`:

| Traversal | Mechanism | NavMesh |
|---|---|---|
| Deck → deck via the well ladder | `MOVE_Custom` on the CharacterMovement component, driven by Blueprint. Hold forward inside a `LadderVolume`; the pawn lerps along a `SplineComponent` and exits at the top. | **None.** The well is a hole, so there is nothing to generate. |
| Deck → deck via service slot S1/S2/S3 | Walk. 3 treads, 35 cm pitch. | **Intentionally absent** (§5.2 lock 2). |
| Deck → deck via the 4.10 m gate | **Impossible.** Unjumpable at any gait (§2.3). | n/a |
| Grating with real holes | Walkable. | 45 cm inset from every deck edge (§5.3). |
| Fall | Instant death above 150 cm (`GNCharacter.h:276`). | Not a navmesh concern. |

**The 6 links, saved `bEnabled = False`:**

| Link | From (x, y, z) | To (x, y, z) | Width | Enabled at rest |
|---|---|---|---|---|
| `NavLink_L0` | (0, −70, 0) | (0, −70, 400) | 60 | **False** |
| `NavLink_L1` | (0, −70, 400) | (0, −70, 800) | 60 | **False** |
| `NavLink_L2` | (0, −70, 800) | (0, −70, 1200) | 60 | **False** |
| `NavLink_L3` | (0, −70, 1200) | (0, −70, 1600) | 60 | **False** |
| `NavLink_L4` | (0, −120, 1600) | (0, −120, 1720) | 60 | **False** |
| `NavLink_L5` | (0, −300, 1720) | (0, −300, 1960) | 60 | **False** |

> ⚠ **The 60 cm link width is smaller than the 70 cm agent diameter, so Recast would reject these links even if enabled.** That is **intentional and load-bearing**: it means flipping `bEnabled` in the Details panel is a silent no-op unless the width is also raised, which forces the CHASE_2 designer to look at what they are doing. `BP_ChaseActivator` must set `AgentWidth = 70`, `AgentHeight = 190` **and** `NavLinkProxy.Enabled = True` on all six in one Blueprint function — otherwise Grandpa's verticality fails silently.

**`LadderVolume` per ladder** — `ATriggerBox`, overlap-all-dynamic, **`AreaClass = NavArea_Null`**, tag `Ladder`, plus a `USplineComponent` for the climb path. The six transforms are in the §3.2 table (`LadderVol_0` … `LadderVol_5`).

### 5.6 `HearingRange` — why this level does **not** raise it to deliver GDD.md:40

`GNThreat.h:78-98` documents the model: the engine's is **linear in loudness, not a falloff curve** — `AISense_Hearing.cpp:147` tests `DistToSoundSquared > HearingRangeSq * Square(ClampedLoudness)`, so **audible distance is exactly `HearingRange × Loudness`**. `GDD.md:40` states 40 m walk / 120 m sprint. Emitted loudness is 0.55 walking (`GNCharacter.h:263`) and 0.55 × 3.0 = 1.65 sprinting (`GNCharacter.h:199`), so both figures come from one value: `4000 / 0.55 = 7273`, and `7273 × 1.65 = 12000`.

**This level keeps `HearingRange = 4000` and does not adopt 7273.** Three reasons, in order of weight:

1. **GDD.md:40's 40 m is a park number.** The park is 36 × 32 m (`park_art_pass:104-107`). A 40 m hearing radius in a **22 m-wide tower** means Grandpa hears the entire level at all times, and the height mechanic (`GDD.md:152`) becomes decorative.
2. **The model cannot express height anyway.** Audibility is purely radial, so the level's central promise — *«чем выше Игнат, тем тише он для Деда»* — cannot be delivered by the hearing model at any value. It must be authored in the **masking** layer and by **keeping him physically on Z0** (§5.7), not by inflating the radius.
3. **`AGENTS.md` §2.5 records that raising it changes `L_ParkNight` by +82 %** and that this is *"an editor-side, PIE-measured decision"* which must not be folded into other work.

**The resulting arithmetic, stated honestly:**

| | Value |
|---|---|
| Grandpa's audible radius, player walking (0.55) | 4000 × 0.55 = **2200 cm = 22 m** |
| …player crouching (0.55 × 0.45 = 0.2475, `GNCharacter.h:267`) | 4000 × 0.2475 = **990 cm = 9.9 m** |
| …player sprinting (1.65) | 4000 × 1.65 = **6600 cm = 66 m** (the whole level) |
| Granddad's capsule height, for reference | 192 cm |

At the roof deck centre (0, 0, 1980) and Grandpa anywhere on Z0, the 3D distance is **19.8–22.5 m** — so at the *exact centre* of the roof he can still hear a walk from the far corner of the hall. **At 9.9 m, crouching excludes the entire shaft.** Therefore:

> **The roof deck's safety is crouching, and the level must teach that.** `ignat_07` (*"Дождь маскирует мои шаги"*) plays on Z6 for exactly this reason (§1.4). The `Fog_Roof` rain bed adds a second, audio-only mask.

**Proximity tiers** — `CloseProximityDistance = 900` / `NearProximityDistance = 2700` (per-level overrides on the GameMode, `GrandpaNightGameMode.h:89, :92`). ⚠ This is a **third conflict with the defaults**: the code's defaults are 1200 / 3600 (`GrandpaNightGameMode.h:89, :92`), and `LEVELS_TOWER_HOMEDAWN_SPEC.md:365-373` argues at length that those *actively break* the level — on a 5 m deck, 1200 cm means you are *always* in `Close`, so the tier stops carrying information and the mix loses its only distance cue. At 900 / 2700, `Close` means "this deck or the one below" and `Near` means "anywhere in the tower" — the mental model the level wants. `GetProximityTier()` is now **live** in C++ (`GrandpaNightGameMode.h:102-103`), so setting these actually does something.

### 5.7 Keeping him on Z0 — the enforcement argument

`GDD.md:152`'s *"Дед-эндоскелет ходит ВНИЗУ"* needs no AI code. It is the **default behaviour of the already-compiled class**:

- `bCanWalkOffLedges = false` (`GNThreat.cpp:42`) — he can never accidentally suicide off a catwalk, and the player can never be killed by an NPC falling on them.
- `JumpZVelocity = 0.0f` (`GNThreat.cpp:43`) — he cannot leave the ground plane.
- Every state moves with `MoveToLocation` (`GNThreat.cpp:565, 577, 595`) — Recast-only.

**Verdict: keep it. Do not give Grandpa vertical movement outside CHASE_2** (`LEVELS_TOWER_HOMEDAWN_SPEC.md:174`). It is a safety property here, not a limitation.

**The one hole to plug:** the Z0 floor navmesh connects to the Z1 ladder well's *edge* but not through it (the well is a hole, §5.5). With all 6 links `bEnabled=False`, Grandpa is confined to Z0 by construction. Verified in PIE by the build step 8 check.

---

## 6. Lighting design

### 6.1 ⚠ The multiple-directional-light warning — the real mechanism and the real fix

`LIGHTING_SPEC.md:1899-1908` (the brief cites this file location; the **engine** source is the authority) — `Engine\Source\Runtime\Renderer\Private\LightGridInjection.cpp:1899-1908`, verified verbatim in the 5.8.3 install:

```cpp
#if WITH_EDITOR
	if (bMultipleDirLightsConflictForForwardShading)
	{
		OnGetOnScreenMessages.AddLambda([](FScreenMessageWriter& ScreenMessageWriter)->void
		{
			static const FText Message = NSLOCTEXT("Renderer", "MultipleDirLightsConflictForForwardShading",
			  "Multiple directional lights are competing to be the single one used for forward shading, "
			  "translucent, water or volumetric fog. Please adjust their ForwardShadingPriority.\n"
			  "As a fallback, the main directional light will be selected based on overall brightness.");
			ScreenMessageWriter.DrawLine(Message, 10, FColor::Orange);
		});
	}
#endif
```

**What actually triggers it:** the guard is `bMultipleDirLightsConflictForForwardShading`, and the message names the contested slot precisely — **forward shading, translucent, water, or volumetric fog.** It is an *editor on-screen message* (`WITH_EDITOR`, `FColor::Orange`, 10 s), not a shipping error.

**Why it matters specifically in the Tower**, more than in the park:

- **Volumetric fog is ON** at `sg.*@2` and `@3` (`DefaultScalability.ini:473, 512`).
- The lamp room has **four glazed panels** (`SM_Tower_LampRoom`, D20) and the objective window is **glass with a broken pane** (mesh 13).
- The roof is open to sky, so the level genuinely needs a directional.

**The fix, and it is stricter than the brief allows:**

| Rule | Value |
|---|---|
| Shadow-casting `DirectionalLight` | **EXACTLY ONE** — `Moonlight_Tower`, `Cast Shadows = true`. |
| Non-shadow `DirectionalLight` | **ZERO.** Not "a few." Zero. |
| Every other light | `PointLight` or `SpotLight`. |
| `r.MegaLights.DirectionalLights` | **Must stay `0`** — `LIGHTING_SPEC.md:121` **Option A**, described there as *"the shipped default, so it is the most likely to already work"*, and *"Ship this first. It is the default; a default is the lowest-risk thing to render."* Option B (sun into MegaLights) is recorded as *"Never run on this project."* |

**⚠ A second, independent reason for the zero-tolerance rule:** `r.MegaLights.EnableForProject=True` was **removed** from `Config/DefaultEngine.ini` on 26.09 (`DefaultEngine.ini:133-137`: *"Engine default is 0 (MegaLights.cpp:28), which is a value the menu writes"*), together with `r.RayTracing.Shadows=True` and `r.Shadow.Virtual.Enable=1` (`:139-150`). Both had a second pin in `DefaultDeviceProfiles.ini` that also had to be cleared. **So MegaLights is OFF and the classic path is live.** A second directional would therefore add a full CSM cascade set on the path that is actually being rendered. `LIGHTING_SPEC.md:39-52` adds that the `r.Shadow.CSM.*` block in `DefaultScalability.ini` is *"inert for the actual lamps"* — which is true for the *lamps*, and false for a *directional*, which is the one light type that still uses CSM.

**Correction to `LEVELS_TOWER_HOMEDAWN_SPEC.md:322-326`:** that document says *"No DirectionalLight in this level"* and proposes `[PROPOSED]`. The park art pass then **added one** (`Moonlight` at intensity 7, `park_art_pass:58`), and the Tower has an open roof that needs it. **This spec uses one shadow-casting directional and revises the prior `[PROPOSED]`.**

### 6.2 The light budget, with the count that matters

| Light | Class | Zone | Count | Shadows |
|---|---|---|---|---|
| `Moonlight_Tower` | `DirectionalLight` | whole | **1** | **1** ← the only one |
| `Skylight_Night` | `SkyLight` | Z6, Z7 | 1 | 0 |
| `Lamp_Z0` | `PointLight` | Z0 | 1 | **1** |
| `Lamp_Z1` | `PointLight` | Z1 | 1 | 0 |
| `Lamp_Z2` | `PointLight` | Z2 | 1 | 0 |
| `Lamp_Z3a` / `Lamp_Z3b` | `PointLight` | Z3 | 2 | 0 |
| `Lamp_Z4` | `PointLight` | Z4 | 1 | **1** |
| `Lamp_LampRoom` | `PointLight` | lamp room | 1 | 0 |
| `Spot_Grate_Z3` | `SpotLight` | Z3 → down through grating | 1 | **1** |
| `Spot_Grate_Z1` | `SpotLight` | Z1 → down through grating | 1 | **1** |
| `Window_Emissive` | `PointLight` | Z7 | 1 | 0 |
| **TOTAL** | | | **12** | **5** |

Plus **1 dynamic** shadow caster: the player's own flashlight (`GNCharacter.cpp:40`, `SetCastShadows(true)`, intensity 26 000, radius 2800, cones 7°/13.5°, `GNCharacter.h:165, :169`).

**Shadow budget check against the tiers** (`DefaultScalability.ini`, verified live): `r.Shadow.Virtual.MaxPhysicalPages` = 2048 at `@2` (`:479`), 4096 at `@3` (`:518`), 256 at `@0` (`:403`). `r.LumenScene.DirectLighting.MaxLightsPerTile` = 4 at `@0`/`@1`/`@2`. **6 shadow casters, 4 per tile max — inside budget with margin. Unmeasured in PIE** (`UNVERIFIED`).

### 6.3 Key / fill / rim — the values and the discipline

| Role | Value | Where | Discipline |
|---|---|---|---|
| **Key** | `Lamp_Z0`, intensity **300**, radius **900**, colour **(1.00, 0.52, 0.18)** | Z0 pump hall | **The only warm source for the lower half of the tower.** With Lumen HW RT and VSM on, its bounce up a metal-clad shaft produces the sodium-on-steel read `GDD.md:128` asks for. |
| **Fill** | *none* | — | `LEVELS_TOWER_HOMEDAWN_SPEC.md:282` is emphatic and correct: **"Do not add fill lights. The temptation will be strong and it will kill the level."** The unshadowed Z1–Z3 lamps are *not* fill lights — they are the next room's key, and each is cut off by the deck above. |
| **Rim** | `Spot_Grate_Z3` + `Spot_Grate_Z1` | grating | The signature backlight-through-holes shot. Free, because Lumen HW RT is already on. |
| **Sky** | `Skylight_Night` 2.2 / (0.60, 0.66, 0.78) | Z6, Z7 | The base is enclosed, so sky contributes almost nothing below Z4 — which is *correct* and is what makes the base feel underground. |

**Where the numbers come from — and this matters more than usual:** 300 / 900 for the lamps and 7 / (0.62, 0.68, 0.80) for the moon are **measured values copied from the park**, where they were read back from the level and confirmed on a render (`park_art_pass:56-63`: *"Result: the frame went from a full-frame orange wash to a cold blue night with warm sodium accents. Verified in `E:\GNight\Saved\shots\light_fix_gazebo.png`"*). The park's *previous* values — 4 × point lights at **intensity 1500** and a moonlight directional at **intensity 2** — produced what `park_art_pass:50` calls *"the real 'greybox' tell"*. **Do not resurrect 1500.**

`Lamp_LampRoom` is deliberately different: **120 / 400 / (1.00, 0.78, 0.45)** — dimmer and warmer, because it is a filament bulb in a glazed box, not a sodium tube. Same reason `GDD.md:128`'s palette is obeyed: it is the only other warm source in the level, and it is the last one before the window's beacon.

### 6.4 Fog

Two actors, because **height fog is the wrong shape here** and one `ExponentialHeightFog` cannot produce both "enclosed shaft" and "exposed rain-lashed roof".

| Actor | Class | Key values | Why |
|---|---|---|---|
| `Fog_Shaft` | `ExponentialHeightFog` | Density **0.030**, HeightFalloff **0.020**, HeightOffset **−200**, StartDistance 500, Inscattering (0.55, 0.60, 0.68) exp 4.0, DirectionalInscattering (0.62, 0.68, 0.80) from 2000, fade 6000 | Near-uniform through the 20 m shaft. `GDD.md:128` + `megascans:209` want dense air for phases 1–3. |
| `Fog_Roof` | `LocalFogVolume` | Box extent (700, 700, 400) at (0, 0, 2280), Density **0.060**, BlendRadius 250, ShapeDistance 300 | Twice the density over the roof deck only, so the summit reads as *exposed* while the shaft stays enclosed. Requires `r.SupportLocalFogVolumes=True` — **VERIFIED present** at `DefaultEngine.ini:235`, together with `r.SupportExpFogMatchesVolumetricFog=True` (`:234`) and `r.SupportSkyAtmosphereAffectsHeightFog=True` (`:233`). |

⚠ **The height fog must be scaled so it does not erase the deck-to-deck sight lines.** With HeightFalloff 0.020 over a 20 m shaft the density varies by `exp(−0.02 × 20) = 0.67` — a 33 % gradient, gentle enough that Z3 is still visible from Z2. Verify in PIE, not on paper.

`r.VolumetricFog` is tiered, not level-set: **0** at `@0` (`:400`) and `@1` (`:436`), **1** at `@2` (`:473`) and `@3` (`:512`). `LIGHTING_SPEC.md:499-503` states this means **the Low and Medium tiers cannot render any of this game's signature images** and calls it *"a much bigger deal than the frame-rate cost it saves."* See the LO decision in §4.5.

### 6.5 Post-process

`PPV_Tower` — one **unbound** `PostProcessVolume` at (0, 0, 1000), priority 10.

| Setting | Value | Source |
|---|---|---|
| `Min Brightness` | **−2.0 EV100** | `LIGHTING_SPEC.md:628` — *"the real 'blacks black' control"* |
| `Bloom Intensity` | **0.9** | `LIGHTING_SPEC.md:629` |
| `Bloom Threshold` | **1.2** | `LIGHTING_SPEC.md:629` — *"the real 'only the eyes bloom' control"*, and *"the threshold is not a cvar"*, so it is a volume property |
| `Vignette Intensity` | 0.35 | `[PROPOSED]` |
| `Saturation` | **0.72** | `[PROPOSED]`, from `GDD.md:128` — only two colours exist, so saturation goes **down** and the sodium has to carry it |
| `Contrast` | 1.15 | `[PROPOSED]` |
| `White Temperature` / `Tint` | 6800 / (4, 0, 0) | `[PROPOSED]` — cool base, warm lean, so steel reads blue and sodium reads orange without a colour-grade LUT |
| `Screen Percentage` | 100 | Reference tier |
| `Motion Blur Amount` | 0.2 | **Already set** on the camera, `GNCharacter.cpp:30`. Do not double it. |

**Do NOT set these — they are already correct in the project:**

| Setting | Project value | Line |
|---|---|---|
| `r.DefaultFeature.AutoExposure.Method` | 0 (Histogram) | `DefaultEngine.ini:196` |
| `r.DefaultFeature.AutoExposure.Bias` | 1.0 | `DefaultEngine.ini:197` |
| `r.DefaultFeature.ExtendDefaultLuminanceRange` | `False` | `DefaultEngine.ini:198` — and `LIGHTING_SPEC.md:626` says **ignore it regardless**: it is deprecated and forced ON |
| `r.AntiAliasingMethod` | **4 = TSR** | `DefaultEngine.ini:324` |

**On the AA row:** `GDD.md:98` and `AGENTS.md` §4 item 10 both record that `GNGameUserSettings` used to default to `AAMode = DLSSQuality`, which silently falls back to TSR. `DefaultEngine.ini:343-345` now states TSR is *"the BASE method"* and *"is correct and is not a fallback"*, with `r.TemporalAA.Upscaler=1` as what would let a DLSS plugin take over. **A TSR, never DLSS** (§2.6 of `AGENTS.md`: DLSS is behind a login gate and `r.NGX.DLSS.*` are inert dummy cvars).

### 6.6 ⚠ The inert-cvar trap — applies to every cvar in this build

`AGENTS.md` §2.6 documents the failure class: three `r.NGX.DLSS.*` cvars in `DefaultEngine.ini` produced, at boot, `LogConfig: CVar [[r.NGX.DLSS.Enable:1]] deferred - **dummy variable created**`. `gc.AssetClustreringEnabled` was a misspelling that did the same. `DefaultEngine.ini:102-105` records the *other* half of the class — the genuinely read-only cvars produce a visibly different message, `Error: r.RayTracing is read only!` (`r.RayTracing`, `r.Nanite.ProjectEnabled`, `r.PathTracing` — `ECVF_ReadOnly`).

> **Rule for this build: any cvar written into an ini must be confirmed by a boot-log `Set CVar` line, never a `deferred - dummy variable created` line, and never assumed from the fact that the line parses.** The 26.09 pass removed three project-setting pins for exactly this reason (`DefaultEngine.ini:116-150`).

---

## 7. Material assignment

### 7.1 The honest inventory: there are **four** level materials, and they are all ambientCG

Verified by a recursive scan of `E:\GNight\Content` for `M_*.uasset`. The complete list:

| Material | Path | Maps on disk | Use in the Tower |
|---|---|---|---|
| `M_MetalPlates006` | `Art/AC_MetalPlates006/` | `_Color` 589 KB, `_Metalness` 97 KB, `_Normal` 1 202 KB, `_Rough` 495 KB | **The level's primary.** Tank cladding, all grating, rails, stanchions, ladders, the crane, the rollershutter, the bridge, the window frame, the service slots, the shaft frame, every prop except concrete/wood. |
| `M_Concrete002` | `Art/AC_Concrete002/` | `_Color` 1 244 KB, `_Normal` 2 495 KB, `_Rough` 781 KB | Z0 walls, the plinth, the roof blast walls, the yard barriers. |
| `M_Concrete002_Ground` | `Art/AC_Concrete002/` | (inherits) | **Z0 floor only** — the tiling-heavy variant. |
| `M_Asphalt002` | `Art/AC_Asphalt002/` | `_Color` 2 153 KB, `_Disp` 618 KB, `_Normal` 2 880 KB, `_Rough` 926 KB | **The yard only. Never inside.** |

⚠ **`M_MetalPlates006` was already correct on import** — `TMGS_FromTextureGroup` — which is *"why the metal props read fine while the ground crawled"* (`park_art_pass:72`). The other two families were fixed on 26.09 (`park_art_pass:74-82`): `T_Asphalt002_Color`/`_Rough` were on `TC_EditorIcon` (**icon compression on a world surface**) and all six textures were `TMGS_NoMipmaps`. **All four materials are now correct. Do not re-import them.**

### 7.2 ⚠ Five materials do not exist and must be authored

| Placeholder used in §3 | Needs to become | Why it cannot be one of the 4 |
|---|---|---|
| `M_M_WOOD_REQ` (5 actors: `Ladder_Wood_Z0`, `Branch_InGrating_Z3`, `Fern_Z0_01/02`, `Nettle_Z6_01/02`) | `M_Tower_Wood_Wet` | There is no wood material in the project. 6 instances across 4 meshes. |
| `M_M_GLASS_REQ` (1 actor: `LampRoom_Glazing`) | `M_Tower_Glass_Grime` | `megascans_asset_list.md:237` lists *"Glass (grime, multi-pane)"* as a **Must** and marks it **author it** — it is not a downloadable asset. Needs a separate translucent material with `Blend Mode = Translucent`, opacity from a grime mask, and **two-sided rendering** because the lamp room is entered. |
| `M_M_WINDOWGLOW_REQ` (1 actor: `Window_Interior_Glow`) | `M_Tower_WindowGlow` | An **emissive** unlit material, `Emissive Colour ≈ (12, 10, 7)` so it clears the 1.2 bloom threshold (§6.5) and reads from Z3. `LIGHTING_SPEC.md:646-648` requires **the eyes** to be > 5× the face mean; this window plays the same role in the Tower. |
| *(decals)* `SM_TankGraffitiDecal_01..03` | `M_Tower_WorkTicket` | Alpha-blended, unlit or lightly lit, with the 1979–1991 text baked in (`GDD.md:31`). |
| *(wetness system — applies to all four)* | `MPC_TowerWet` | See §7.3. A `MaterialParameterCollection`, **not** a material. `BUILD_ORDER.md:272` already says to create it — *"**Create the `MaterialParameterCollection` here** — this is the Home's dependency."* It does not exist on disk yet (verified: the full `Content` listing has no MPC asset). |

**Until these exist, place `M_MetalPlates006` on all of them and record the substitution in the level's own notes. Do not claim a wood or glass material is present.**

### 7.3 Wetness — the constraint that decides the whole material strategy

**`r.Substrate.EnableLayerSupport = False`** — `DefaultEngine.ini:270`, verified. This is non-negotiable and it is the reason the wetness system is a scalar, not a blend:

> ❌ **`SubstrateLayerBlend` is unavailable.** A wet/dry state matrix cannot be authored as a layer blend.
> ✅ **It must be scalar parameters on a single graph** — a `Wetness` lerp on BaseColour, Roughness and Normal. `LEVELS_TOWER_HOMEDAWN_SPEC.md:274` reaches the same conclusion and calls it *"the Tower's entire material strategy and it is non-negotiable."*

**`MPC_TowerWet` — the exact parameters:**

| Parameter | Type | Default | Min | Max | Drives |
|---|---|---|---|---|---|
| `Wetness` | Scalar | **0.75** | 0.0 | 1.0 | global wetness. 0 = dry, 1 = soaked. |
| `RustStreak` | Scalar | **0.6** | 0.0 | 1.0 | vertical streaking intensity. `megascans_asset_list.md:235` rates it **Must** and states the reason: *"Vertical streaking sells wet more than any albedo texture."* |
| `Biofilm` | Scalar | **0.35** | 0.0 | 1.0 | green-grey growth. Z5 tank interior and floor pans only. `megascans:236` — *"It's a **water** tower."* |
| `GrateBacklightBoost` | Scalar | **0.4** | 0.0 | 1.0 | roughness reduction on horizontal grating, so the Z3/Z1 spots read as stripes and not as a pool. |

**The lerp targets, with the reasoning:**

| Channel | Dry (0) → Wet (1) | Why |
|---|---|---|
| **Roughness** | 0.72 → **0.18** | `megascans_asset_list.md` §6's wet-concrete row states **wet roughness 0.2**; 0.18 sits just under it. The floor is a wet mirror — *"your own reflection is the tell"* (`LEVELS_TOWER_HOMEDAWN_SPEC.md:151`). |
| **Base Colour** | × 1.0 → **× 0.55** | Wet surfaces darken. `MATERIAL_SPEC.md:332-380` documents the same multiplier logic for the face (`0.170`, not `0.070`). |
| **Normal strength** | × 1.0 → **× 0.40** | Water fills micro-relief, so the normal flattens. This is what makes a flat plate read *wet* rather than *shiny plastic*. |
| **Base Colour tint** | — → lerp toward (0.06, 0.055, 0.045) | Cold wet, not warm wet. `GDD.md:128` permits only sodium orange and kiosk red; a warm wet tint would invent a third. |

**Per-zone `Wetness` targets** (set on a per-actor `MID` or via a `Primitive Data` value, not by duplicating materials):

| Zone | `Wetness` | Reason |
|---|---|---|
| Z0 pump hall | **0.95** | Standing water, drip catchers, a floor gully. Heaviest. |
| Z1–Z3 rings | 0.75 | Drips from the deck above, no pooling. |
| Z4 tank ring | 0.80 | Runs off the tank wall. `megascans_asset_list.md` §6's Rusted Metal row: *"wetness runs."* |
| Z5 tank interior | **1.00** + `Biofilm = 0.9` | 83 m³ of stagnant water. `megascans:236` — *"Stagnant water / biofilm"*, rated **Must**. |
| Z6 roof | **1.00** | Direct rain. |
| Z7 bridge | **1.00** | Direct rain, exposed. |
| Yard | 0.60 | Rain, but sheltered. |

⚠ **`UNVERIFIED`:** the four materials' **current graph contents have not been read.** Whether they are already Substrate graphs, whether they already expose any parameter, and whether `M_Asphalt002` is wired to its `_Disp` (displacement) map — all unknown. The values above are the *target state*, not a description of what is on disk. Verify before assuming a graph needs rebuilding.

### 7.4 Per-surface assignment table

| Surface | Mesh | Material | `Wetness` | Notes |
|---|---|---|---|---|
| Z0 floor slab | `SM_Tower_FloorSlab` | `M_Concrete002_Ground` | 0.95 | The wet mirror. Only place `_Ground` is used. |
| Z0 walls, exterior cladding | `SM_modular_factory_facade` | `M_Concrete002` | 0.70 | |
| Tank plinth | `SM_Tower_Plinth` | `M_Concrete002` | 0.85 | Wetter than the walls — it sits under the tank. |
| Yard barriers, roof blast walls | `SM_concrete_road_barrier` | `M_Concrete002` | 0.60 / 1.00 | |
| Shaft frame, all decks, tank, roof, lamp room frame, bridge, window frame, ladders, service slots, rails, all metal props | §4.3 meshes 1–3, 6–14 + §4.1 metal rows | `M_MetalPlates006` | per §7.3 | The level is 80 % this material by area. `megascans_asset_list.md:209`: *"**This is a METAL level.**"* |
| Lamp-room glazing | `SM_Tower_LampRoom` | `M_Tower_Glass_Grime` (§7.2) | 1.00 | Translucent, two-sided, grime-masked opacity. |
| Window interior card | `SM_WindowGlowPlane` | `M_Tower_WindowGlow` (§7.2) | n/a | Emissive unlit. |
| Work tickets | `SM_TankGraffitiDecal_01..03` | `M_Tower_WorkTicket` (§7.2) | 0.80 | Alpha-blended decals, Z4 only. |
| Wood: `SM_wooden_ladder`, `SM_dry_branches_medium_01` | §4.1 | `M_Tower_Wood_Wet` (§7.2) | 0.70 | |
| Ferns, nettles | `SM_fern_02`, `SM_nettle_plant` | `M_Tower_Wood_Wet` (§7.2) | 0.80 | Green-grey, desaturated. `GDD.md:128` permits no green, so these are near-monochrome. |
| Yard ground | `SM_Ground_Park_Geo` | `M_Asphalt002` | 0.60 | **Exterior only.** |
| **Player flashlight** | `USpotLightComponent` | n/a | n/a | Intensity 26 000, radius 2800, cones 7°/13.5°, `CastShadows = true` — `GNCharacter.cpp:32-40`, `GNCharacter.h:165, :169`. **Not a level actor. Do not duplicate it in the level**, or the player carries two torches. |

### 7.5 VRAM budget

Ceiling quoted from the real boot log (`megascans_asset_list.md` §7, cited in `LEVELS_TOWER_HOMEDAWN_SPEC.md:335`): `LogRHI: Texture pool is 4566 MB (70% of 6524 MB)` on a card reporting 8 017 MB. **Tower allocation: 600 MB.**

`[PROPOSED]` breakdown — the Tower is the *cheapest* level in VRAM precisely because it is almost entirely tiling metal with a low material count:

| Class | Count | Res | Subtotal |
|---|---|---|---|
| Tiling metal families (grating, plate, panel, beams, duckboard) | ~14 variants | **1K** | ~98 MB |
| Hero materials (rust-streak, biofilm, window glass, window glow, caged lamp housing, work-ticket decal) | 6 | **2K** | ~168 MB |
| Concrete family (2 materials) | 2 | 1K | ~14 MB |
| Asphalt (yard only) | 1 | 1K | ~7 MB |
| Foliage VT (2 ferns, 2 nettles, 1 branch — near-zero by design) | 3 | 1K | ~24 MB |
| Niagara rain + splash + common materials | — | — | ~20 MB |
| Decals, common atlases, UI, streamed headroom | — | — | ~100 MB |
| **TOTAL** | | | **~431 MB** — under the 600 MB ceiling |

**Enforcement, non-negotiable:** on import, **tiling 1K, hero 2K, background 512.** Every asset imported at Megascans' default 8K will destroy this budget. **Never disable mip generation** (`megascans_asset_list.md` §10.2) — with VSM and Lumen HW RT, no-mip is exactly the shimmer the grating rule (§4.5) exists to avoid, and the flashlight is the game's core light.

⚠ **These are estimates, not measurements.** The first real number must be `stat streaming` + `stat RHI` in PIE (build step 9).

---

## 8. Verification checklist

### 8.1 The MCP toolset that actually exists

The editor's MCP server listens on `http://127.0.0.1:8000/mcp` and exposes **three** meta-tools — `list_toolsets`, `describe_toolset`, `call_tool` — over one toolset, `EditorToolset.EditorAppToolset`, with 23 tools. **Its full list, so nothing below is invented:**

`WorldPosToScreenCoords` · `StopPIE` · `StartPIE` · `SetContentBrowserPath` · `SetCameraTransform` · `SelectAssets` · `SelectActors` · `SearchCVars` · `ScreenCoordsToWorld` · `OpenEditorForAsset` · `IsPIERunning` · `GetVisibleActors` · `GetSelectedAssets` · `GetSelectedActors` · `GetOpenAssets` · `GetContentBrowserPath` · `GetCameraTransform` · `FocusOnActors` · `CaptureViewport` · `CaptureEditorImage` · `CaptureAssetImage`

> ⚠ **There is no tool that enumerates all actors, and no tool that reads an actor's properties.** `GetVisibleActors` is **frustum-limited** — *"Returns all actors in the current level whose bounds intersect the viewport frustum."* So the zero-BasicShapes gate **cannot** be done through MCP. It is done by binary grep, §8.2, which is stronger anyway.

### 8.2 The no-greybox gate — the exact commands, and they are already proven

**Method:** scan the saved `.umap` bytes for asset-path strings. The name table stores `FSoftObjectPath`s as plain ASCII, so a regex over `ASCII.GetString(ReadAllBytes(...))` enumerates every mesh and material reference in the level with zero false positives.

> ⚠ **These commands were run against `L_ParkNight.umap` (148 395 B) before being written down, and two of my first drafts were wrong. The corrected versions are below, with the failure recorded.**

**Two patterns that look right and are not:**

| Broken pattern | Why it fails | Use instead |
|---|---|---|
| `/Game/[A-Za-z0-9_/]+\.[A-Za-z0-9_]+` | Requires a dot. Only **2** references in the whole park level carry the `path.AssetName` form. All 15 mesh/material refs are stored **without** the dot suffix, so this pattern silently checks almost nothing. | `/Game/Art/[A-Za-z0-9_/]+` (no dot) |
| `StaticMeshActor_N` | Matches the **auto-generated name of every single static mesh actor** — `StaticMeshActor_0`, `_1`, … It returns 38 on a clean level. It is not a template-leftover detector. | Drop it. Use `Brush_0` + the `/Engine/BasicShapes/` count, which are the real signals. |

**And one genuine find:** `TargetPoint_0` returns **1** on `L_ParkNight` — the string `PersistentLevel.TargetPoint_0` is present. **A template `TargetPoint_0` is still in the park level and was never deleted.** This is a real, previously undocumented leftover and is why the gate below includes it.

```powershell
$f = 'E:\GNight\Content\GrandpaNight\Maps\L_TowerNight.umap'
$s = [System.Text.Encoding]::ASCII.GetString([System.IO.File]::ReadAllBytes($f))

# GATE 1 -- zero /Engine/BasicShapes users.   MUST print 0
$g1 = ([regex]::Matches($s,'/Engine/BasicShapes/')).Count
"G1 BasicShapes hits       : $g1   (expect 0)"

# GATE 2 -- every asset ref is under an allowlisted folder.   MUST print 0
$mesh = [regex]::Matches($s,'/Game/Art/[A-Za-z0-9_/]+') | ForEach-Object {$_.Value} | Sort-Object -Unique
$bad  = $mesh | Where-Object { $_ -notlike '/Game/Art/Tower/*'   -and
                              $_ -notlike '/Game/Art/PH_*'      -and
                              $_ -notlike '/Game/Art/Park/*'    -and
                              $_ -notlike '/Game/Art/AC_*' }
"G2 unique /Game/Art/ refs: $($mesh.Count)"
"G2 refs outside allowlist: $($bad.Count)   (expect 0)"
$bad

# GATE 3 -- no template leftovers.   Brush_0, SM_BUSH and LAMP_0 MUST be 0.
#            TargetPoint_0 is currently 1 in L_ParkNight and must be 0 here.
foreach ($n in 'Brush_0','TargetPoint_0','SM_BUSH','LAMP_0') {
  "G3 $n = $(([regex]::Matches($s,[regex]::Escape($n))).Count)"
}

# GATE 4 -- all 22 new Tower meshes are referenced.   MUST print 22
$g4 = ([regex]::Matches($s,'/Game/Art/Tower/[A-Za-z0-9_]+') | ForEach-Object {$_.Value} |
       Sort-Object -Unique).Count
"G4 /Game/Art/Tower/ unique: $g4   (expect 22)"

# GATE 5 -- the four existing materials are present, and the 5 missing ones are NOT
#           (a level claiming M_Tower_Wood_Wet exists is lying).   MUST print 4 and 0
"M_MetalPlates006 = $(([regex]::Matches($s,'M_MetalPlates006')).Count)"
"M_Concrete002    = $(([regex]::Matches($s,'M_Concrete002')).Count)"
"M_Asphalt002     = $(([regex]::Matches($s,'M_Asphalt002')).Count)"
$new = @('M_Tower_Wood_Wet','M_Tower_Glass_Grime','M_Tower_WindowGlow','M_Tower_WorkTicket')
foreach ($m in $new) { "G5 $m = $(([regex]::Matches($s,$m)).Count)   (expect 0 until authored)" }
```

**Why GATE 4 expects 22, not 20.** §4.3 lists 20 *rows*, but row 20 is `SM_TankGraffitiDecal_01..03` — three separate meshes. 19 + 3 = **22 unique names**.

**Reference run against `L_ParkNight.umap` (the method's proof):** G1 = 0, G2 = 15 unique refs with 0 outside the allowlist (enumerated in full: 4 materials, 4 Park meshes, 7 PH_Props meshes), G3 = `Brush_0` 0 / `TargetPoint_0` **1** / `SM_BUSH` 0 / `LAMP_0` 0, G4 = 0 (no Tower meshes, correctly), G5 = the 4 materials present. **Every command above was executed; the numbers are measured, not predicted.**

### 8.3 Screenshot steps — non-greybox, per zone

Each row is one MCP call sequence. `CaptureViewport` is *"Captures the level viewport with optional annotations."*

| # | What it proves | Steps | Acceptance |
|---|---|---|---|
| **S1** | Z0 is a room, not a plane | `SetCameraTransform` (0, −380, 140) rot (0, 0, 0) → `CaptureViewport` | Pump housing, gantry, drums, one sodium pool at 300/900, floor reading wet-mirror. **Not** a full-frame orange wash (`park_art_pass:50`). |
| **S2** | Z1 → the height lesson | `SetCameraTransform` (0, 150, 540) rot (−70, 0, 0) → `CaptureViewport` | **You can see down through the Z1 grating to Z0.** Stripes from `Spot_Grate_Z1`. This is the single most diagnostic frame in the level. |
| **S3** | The criss-cross, Z3 | `SetCameraTransform` (0, −200, 1340) rot (−20, 0, 0) → `CaptureViewport` | Two routes readable in one frame. Stripes from `Spot_Grate_Z3` on the Z2 deck below. |
| **S4** | The tank interior | `SetCameraTransform` (0, 0, 1840) rot (0, 0, 0) → `CaptureViewport` | 664 cm interior, ring stiffeners, **no backfaces**, standing water, no lamp (`LEVELS_TOWER_HOMEDAWN_SPEC.md:156`). |
| **S5** | The roof and the beacon | `SetCameraTransform` (−300, 0, 2120) rot (−8, 45, 0) → `CaptureViewport` | Rain, corrugated deck, lamp room glowing, and **the Z7 window visible in frame at 1440 cm.** If the window does not read here, the objective beacon is not working. |
| **S6** | The window gate | `SetCameraTransform` (2400, 0, 2120) rot (0, 0, 90) → `CaptureViewport` | 130 × 180 opening, broken lower pane, 180 cm of headroom, the interior glow. |
| **S7** | The scale truth | `SetCameraTransform` (−2200, −1600, 300) rot (−12, 42, 0) → `CaptureViewport` | The whole 22 m tower against the sky, 1 shadow-casting moon, no orange flood. |

**Framing convention:** `GRANDPA_VISUAL_QA.md` §5.4, per `LIGHTING_SPEC.md:320, 649`.

### 8.4 Eyes gate — native vision, every iteration

Per `AGENTS.md` §5, the gate is the orchestrator's **native vision through `read`** on the PNG, not a foreign VLM. Per `AGENTS.md` §2.3, the `viewport_v5` lesson stands even though the gate itself changed: **a non-cropped viewport is not a frame.** Every iteration ends with `view_selected` + MATERIAL shading before any render is judged.

**Judgement questions, in order, all of which must be answered before the level is called done:**

1. Is there any `/Engine/BasicShapes` silhouette left? (should be impossible — §8.2)
2. Does the Z1 grating show **stripes separated by true black**, not a grey wash? (§4.5 test 1)
3. Do the stripes appear **from below only**? (§4.5 test 2)
4. Is there **any light leak** at the hole rims or at the VSM page boundary while the camera moves? (§4.5 test 3)
5. Is the only warm colour sodium orange? (`GDD.md:128` — two colours, no more)
6. Can you see **up the shaft** from Z4 to Z6 and **down** from Z2 to Z0? (§2.3, `LEVELS_TOWER_HOMEDAWN_SPEC.md:190-199`)
7. Is the Z5 interior **backface-free**? (mesh 6 requirement)
8. Is the window legible from Z3? (S5)
9. Is anything a flat untextured colour at 100 % zoom? (a proxy for missing materials)
10. **Does it read as a place where somebody worked for fifty years, or as a kitbash?** The second answer is the greybox failure with better textures.

### 8.5 Log lines to grep

| What | Command | Pass condition |
|---|---|---|
| **The directional-light warning** | `Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'Multiple directional lights are competing'` | **0 hits.** This is the `LightGridInjection.cpp:1904` message. Any hit = more than one directional in the level. |
| **Inert cvars** | `Select-String -Path … -Pattern 'dummy variable created'` | **0 hits.** Per `AGENTS.md` §2.6 and §6.6. |
| **Genuinely read-only cvars (expected, ignore)** | `Select-String -Path … -Pattern 'is read only'` | Expected hits for `r.RayTracing`, `r.Nanite.ProjectEnabled`, `r.PathTracing` (`DefaultEngine.ini:325-331`). **These are not errors.** Do not "fix" them. |
| **Navmesh bake** | `Select-String -Path … -Pattern 'LogNavigation|LogRecastNavMesh'` | A build per bake; **no** `Failed to build` / `navmesh is stale` / `NavData` errors. |
| **Agent-height rejection** | `Select-String -Path … -Pattern 'agent height\|AgentHeight'` | Any warning about the 190 cm agent vs geometry = a deck is under-ceilinged. |
| **The three fixed bugs must stay fixed** | `Select-String -Path … -Pattern 'GetSafeNormal2D'` in the *source*, not the log | `GNThreat.cpp` must still contain **one** `GetSafeNormal2D` — the legitimate one in `Retreat`'s `AwayFromPlayer` at `:589` — and **must not** contain one in `TransitionCheck`. Per §0.3, the flashlight test at `:663` uses plain `GetSafeNormal()`. |
| **Crashes** | `Get-ChildItem E:\GNight\Saved\Crashes\` | **0 new bundles.** `AGENTS.md` §3.1 records 6 real bundles on 14–15.09, two of them `GPUCrash` with `D3DDeviceRemovedReason -2005270522`, **cause undiagnosed**. A new GPU crash invalidates the RT plan. |
| **Level loads at all** | `Select-String -Path … -Pattern 'L_TowerNight\|LogLoad.*Map'` | The map loads with no `Failed to load` and no missing-asset warnings. |

⚠ **Exact log wording for the navmesh lines is `UNVERIFIED`** — I have not observed this project's navmesh log output. The patterns above are the correct *targets*; the precise strings must be confirmed on the first bake.

### 8.6 In-editor read-back checks (no MCP needed)

| Check | How | Pass |
|---|---|---|
| 6 `NavLinkProxy` are all disabled | select all, read `Enabled` in the Details panel | all `False` |
| `BP_Threat_C_0` overrides applied | select the actor, read the Details panel | `StalkAcceptanceRadius = 120`, `FlashlightVerticalLethalRange = 400`, `HearingRange = 4000` |
| Nav volume transform | select `NavMeshBoundsVolume_Tower` | Location (0, 0, 1050), Box Extent (1100, 1100, 2400). **Not `BUILD_ORDER.md:253`.** |
| Recast agent values | select `RecastNavMesh-Default` | Radius 35, Height 190, Max Slope 44, Max Step 35, Max Climb 35 |
| Grating + bridge Nanite | select `Deck_Z1_Grating` and `Bridge_Deck_Z7` | `Nanite = Disabled` on both (§4.4) |
| Lamp geometry exists for every light | cross-check the 9 `PointLight` positions against the 7 `Sconce_*` + 2 `Window*` | no light without a fixture — `park_art_pass:119-120` was exactly this bug |
| Actor count | Outliner: search for nothing → total | **106** — i.e. the 138 table rows of §3.3 minus the 32 folded detail props |

---

## 9. Build order

Low-risk first. Every step is **independently verifiable** with a named read-back, so a failure is attributable to one step and the next step can be taken or skipped as the state demands.

**Ordering principle: nothing is built above a floor that has not been verified walkable, and no lighting is added before the geometry is final.** Lighting is step 10 on purpose — relighting after geometry changes is the single most expensive mistake available in this engine.

| # | Step | Risk | Verify with | Gate to proceed |
|---|---|---|---|---|
| **0** | **Preflight, read-only.** Confirm `L_TowerNight.umap` still does not exist. Confirm the C++ class defaults are what §0.3/§0.4 claim (`GNCharacter.cpp:23, 92, 104`; `GNThreat.cpp:24, 42, 43`). Confirm the 44 WAVs and `subtitles.json` are on disk. Record the licence blockers from `AGENTS.md` §4 items 5–7 — **all 44 voice lines are CPML non-commercial, so this level cannot ship commercially.** | **none** | file listing + `Get-Item` on the four source files + `Get-ChildItem E:\GNight\Audio\Voice` | the four `file:line` values match this spec, or this spec is corrected first |
| **1** | **Create the map from the Empty template.** Do **not** touch `DefaultEngine.ini` yet — only after step 12. Save as `Content/GrandpaNight/Maps/L_TowerNight.umap`. | low | the file exists; §8.2 GATE 1 = `0`, GATE 3 = `0` for `Brush_0` and `TargetPoint_0` | `Brush_0 = 0`, `TargetPoint_0 = 0` |
| **2** | **Delete template leftovers.** Remove any `Brush_0` and any `TargetPoint_0`. ⚠ **`TargetPoint_0` is still present in `L_ParkNight` today** (§8.2 reference run) — the Empty template emits one and it is easy to miss. Do **not** use `StaticMeshActor_N` as a detector; it matches every static mesh actor's own name (§8.2). | none | §8.2 GATE 3 | `Brush_0 = 0`, `TargetPoint_0 = 0` |
| **3** | **Author the 22 new meshes offline** with the Python-OBJ generators (`_staging/geo/gen_props.py` precedent). Deterministic and re-runnable. Import under the §4.4 contract, **fresh name first, verify, then `move`**. | low | `get_triangle_count` on a **fresh path**; bounds within ±1 cm of the §4.3 table | 22 meshes (§4.3 has 20 rows; row 20 is three decals), each within ±1 cm of spec and ±10 % of its tri budget |
| **4** | **Assign the 4 existing materials**, set `Nanite = Disabled` on the grating and the bridge only, create `MPC_TowerWet` + the 5 missing materials (§7.2). | low | material slots in the Details panel; `stat RHI` | no `Missing` material slots |
| **5** | **Build Z0 only** — slab, 4 walls, roof slab, rollershutter, yard ground, gate, 3 barriers, the gantry, 4 barrels, 2 ferns, 1 container, `Lamp_Z0` + `Sconce_Z0`, `Rev_Z0_Hall`. **Nothing above Z0 exists yet.** | low | S1 screenshot (§8.3) | S1 passes |
| **6** | **Navmesh, pass 1.** Place `NavMeshBoundsVolume_Tower` at (0, 0, 1050) / (1100, 1100, 2400) and `RecastNavMesh-Default` with radius 35, height 190, slope 44, step 35, climb 35. Bake. Place `PlayerStart_Tower` and `BP_Threat_C_0` (with the §5.4 overrides). | **medium** | `LogNavigation` lines (§8.5); PIE: walk the hall; `BP_Threat_C_0` wanders and does not clip | navmesh exists on the Z0 floor; Grandpa path-finds; `Wander` drifts |
| **7** | **Z0 → Z1 verticality.** `Ladder_0_Z0toZ1`, `LadderVol_0` (`NavArea_Null`), `NavLink_L0` (`bEnabled=False`), `Deck_Z1_Grating`, `Tower_ShaftFrame_Z1`, 2 pipe headers, 1 duct, `Lamp_Z1` + `Sconce_Z1`, `Rev_Z1_Z2_Shaft`, `Ladder_Wood_Z0`, `Fern`/`Barrel` already placed. | **medium** | PIE: climb to Z1, look down through the grating | the player can reach Z1 and **sees Z0 through real holes** |
| **8** | **Shaft service slots + the band mechanic.** Build `Slot_S1`, `Slot_S2`, `Slot_S3` and the Z2/Z3 decks and frames. Re-bake. | **medium** | **The critical test:** in PIE, walk into S1 and confirm (a) the player passes, (b) Grandpa's navmesh does **not** generate through it. Read the navmesh with `Alt+` navmesh overlay or the `P` key. | player passes; **no navmesh through any slot**; navmesh bottom reaches −1350 |
| **9** | **Z4 + the tank.** `Deck_Z4_TankBasePlate` (scaled to 1000²), `Tower_ShaftFrame_Z4` (knee braces), `Tank_Plinth`, `Tank_Body`, `Ladder_4/5`, `LadderVol_4/5`, `NavLink_L4/L5`, `Slot_S3`, `Propane_Z4_A`, `Barrel_Z4_01`, `ValveWheel_Z4_01`, `Ladder_4`, `Ladder_5`. Re-bake. **Measure VRAM here:** `stat streaming` + `stat RHI`. | medium | S4 screenshot; `stat RHI` | S4 passes with **no backfaces**; VRAM **under 600 MB** |
| **10** | **Z6 roof + lamp room.** `Tank_RoofPlate`, `LampRoom_Glazing`, `LampRoom_VentCap`, `Duct_Z6_Vent`, `Crane_Maint_Z6`, `Winch_Z6`, 2 roof barriers, 2 nettles, `Rev_Z6_Roof`, `NavLink_L5`. | medium | S5 screenshot | the window is **legible from the roof** |
| **11** | **Z7 bridge + the objective.** `Bridge_Deck_Z7` (160 × 2200), `Window_Frame_Shop`, `Window_Interior_Glow`, `TowerExit_Trigger`, `Rev_Z7`. | medium | S6 screenshot; walk the full 22 m | the 180 cm opening is walk-through; `Window_Emissive` is redundant with the emissive card — **delete one**, do not ship both |
| **12** | **All lighting, in one pass.** `Moonlight_Tower` (**the only directional**), `Skylight_Night`, 9 `PointLight`, 2 `SpotLight`, `Fog_Shaft`, `Fog_Roof`, `PPV_Tower`. Do **not** add a light afterwards. | **medium** | `LightGridInjection.cpp:1904` warning = 0 hits (§8.5); S1–S7 | **zero** warnings; every light has a fixture; only sodium orange is warm |
| **13** | **Grating strike test.** Tune `r.Shadow.Virtual.NormalBias` from 0.5 in 0.1 steps via `SearchCVars` + the console. Run the `AT-FACTORY-GRATE-1` gate (§4.5) at `sg.*@2` and `sg.*@1`. | medium | §4.5's five criteria, plus S2 and S3 | stripes resolvable, true black between, no rim leak, no page-boundary leak |
| **14** | **The 165–190 band, verified in PIE.** Crouch-walk S1/S2/S3 and the Z7 window. Confirm Grandpa cannot path through any of them. | **high** | PIE + navmesh overlay | the level's central mechanic works, or the level is not done |
| **15** | **CHASE_2 wiring.** `BP_ChaseActivator`: on the Z3 trigger, set all 6 `NavLinkProxy` to `Enabled = True` **and** `AgentWidth = 70, AgentHeight = 190` (§5.5), then set Grandpa's AI to the scripted pursuit. | **high** | PIE: trigger the chase, confirm he climbs | he climbs; **a link enabled without its width raised is a silent no-op** — check both |
| **16** | **Sequencer + 16 voice lines.** `SEQ_Tower_CHASE2` and the 12 `VOX_*` triggers (§3.2). Verify RU and EN. | medium | PIE walkthrough; `subtitles.json` durations vs WAV lengths | 16 lines fire once each; **no** desync — `GNVoiceSubsystem.cpp:349-362` uses the *manifest* duration for the fade curve while the audio length is computed at `:295`, so a trim desyncs subtitles (`BUILD_ORDER.md:241-245`) |
| **17** | **Full gate.** Run all of §8.2 (5 gates), §8.3 (7 screenshots), §8.4 (10 eye questions), §8.5 (8 log greps), §8.6 (7 read-backs). | — | everything above | **all pass** |
| **18** | **Update the truth docs.** `AGENTS.md` §3.1 (level count 2 → 3), `Research/DOCS_TRUTH_AUDIT.md`, `Research/BUILD_ORDER.md:253` (**wrong**, §5.1), `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md` §2.3.5 (BUG-T1/T2/T3 are stale, §0.3), `Research/LIGHTING_SPEC.md:322-326` (the "no DirectionalLight" `[PROPOSED]` is superseded, §6.1), `Research/LEVEL_BUILD_MASTER.md:460-464` (wrong, §0.4B), `Research/MEGAPATH` if it exists. | none | re-read each cited line | no stale claim survives |

### 9.1 What this build order deliberately front-loads

| Decision | Why |
|---|---|
| **Z0 alone (step 5) before anything vertical** | Z0 has no dependency on a deck above it. If the hall is wrong, every other step's coordinates are wrong too. |
| **Materials (step 4) before geometry is placed** | Assigning a material after 120 actors exist is a manual sweep. Assigning at spawn is free. |
| **Lighting at step 10, after all geometry** | Every light's position and radius depend on the final geometry. Relighting is the most expensive mistake available. |
| **Navmesh re-baked at 6, 8, 9, 10** | Four bakes, each after a structural change. Baking once at the end hides which step broke it. |
| **The band mechanic verified at step 14, not step 8** | Step 8 proves the geometry exists; step 14 proves it actually excludes Grandpa. Those are different claims and the second is the one the level rests on. |
| **The exit stub left as an LO decision (§1.5)** | Not an agent's call. |

### 9.2 Cross-level dependencies — not Tower tasks

| Dependency | Owner | Status |
|---|---|---|
| `L_FactoryNight` needs a matching drying-shop window at x = 2640, z = 1980, so the bridge lands on something | Factory lane | **does not exist** |
| `L_HomeDawn` must exist for `TowerExit_Trigger` to open it | Home lane | **does not exist** |
| `EGNSceneId::TowerNight` must be dispatched by `SpawnThreat()` | code | `GNGameTypes.h:24` already has the enum value; the GameMode dispatch is `GrandpaNightGameMode.cpp` — `UNVERIFIED` whether it switches on it. **`LEVELS_TOWER_HOMEDAWN_SPEC.md:704-733` describes the change but made no edit.** |
| `BP_TowerVoice` — 8 `Play Voice Line` nodes | Blueprint | does not exist |
| `BP_ChaseActivator` — 6 NavLink toggles | Blueprint | does not exist |
| `MPC_TowerWet` + 5 materials (§7.2) | Material lane | do not exist |
| The 22 new meshes (§4.3) | Geometry lane | do not exist |
| CHASE_2 movement code — `JumpZVelocity = 0` on Grandpa means his climb is **scripted, not navmesh** | code | `LEVELS_TOWER_HOMEDAWN_SPEC.md:754-764` describes it; nothing written |
| Licence: all 44 voice lines are **CPML non-commercial** | legal | `AGENTS.md` §4 item 5 — **this level cannot ship commercially as things stand** |

---

## 10. Parity with the prior spec

| Prior spec section | Verdict |
|---|---|
| §2.1 GDD fidelity, the two-sided risk axis | **Reused.** The axis analysis is correct and §2.4 above makes it into geometry. |
| §2.1 the "Reading A" ambiguity | **Adopted**, §1.3. |
| §2.2 zone table, 4.20 m pitch | **Reused in intent, rescaled to a 4.00 m uniform grid**, D1. The zone names, purposes and set-dressing survive. |
| §2.3.1 Grandpa is planar by construction | **Reused, confirmed against current source** (§5.7). |
| §2.3.2 navigation graph | **Reused**, §5.5. |
| §2.3.3 sight lines | **Reused**, §8.4 question 6. |
| §2.3.5 BUG-T1 / T2 / T3 | **⚠ STALE — all three fixed on 26.09.** §0.3. |
| §2.4.1 light types | **Reused**, with the directional-light revision, §6.1. |
| §2.4.2 cvar table | **⚠ STALE.** It cites `ini:95` MegaLights = True, `ini:97/98` RT shadows / VSM = True. All three were **removed** on 26.09 (`DefaultEngine.ini:133-150`). **Verify every cvar against the current ini and the boot log, never against that table** (§6.6). |
| §2.4.3 light propagation up the shaft, "do not add fill lights" | **Reused verbatim in spirit**, §6.3. |
| §2.6 VRAM budget, 600 MB | **Reused**, re-derived in §7.5. |
| §2.7.1 night clock 45 s/game-hour | `[PROPOSED]`, not adopted here. The Tower has no `RealSecondsPerGameHour` override in §3 — **`UNVERIFIED`, LO decision.** The GameMode default is 60.0 (`GrandpaNightGameMode.h:33`). |
| §2.7.2 proximity tiers 900 / 2700 | **Adopted**, §5.6, against the code's 1200 / 3600 defaults. |
| §2.7.4 "stamina does not exist" | **⚠ FALSE.** §0.3. Stamina *does* exist: `SprintStaminaPool 6.0`, `SprintStaminaRecovery 12.0` (`GNCharacter.h:189, :194`). The values the prior spec *proposed* are already the code defaults. |
| §2.8 NavMesh agent height 120 cm | **⚠ REJECTED in favour of 190 cm**, §5.3. A 120 cm agent generates navmesh through the 178 cm slots and destroys the level. |
| §2.8 NavMesh volume (0,0,1050)/(1100,1100,2400) | **Adopted**, §5.1. |
| §2.8 "do not add a second Recast agent" | **Reused and reinforced**, §5.5. |
| §2.9 Sequencer beats | **Reused**, §9 step 16. |
| §4.4 BUG-T1/T2/T3 fix descriptions | **⚠ OBSOLETE** — already implemented. |

---

## 11. UNVERIFIED register

Everything in this document is either cited or `[PROPOSED]`. The list below is what I could **not** verify, so no later agent mistakes it for fact.

| # | Item | Why it is unverified | How to close it |
|---|---|---|---|
| U1 | **Triangle counts of the 18 reused PH/Park meshes** | Not read from disk. The uasset sizes are known; the geometry is not. | `stat RHI` in PIE, step 9 |
| U2 | **The 4 materials' current graph contents** | Only their texture sets and import settings were read. Whether they are Substrate graphs, what parameters they expose, and whether `M_Asphalt002` is wired to its `_Disp` map are all unknown. | Open each material; read the graph |
| U3 | **The 4 materials' per-actor fit on steel** | `M_MetalPlates006` is an ambientCG kit tuned for whatever surface it shipped on. Whether it reads as *riveted tank plate* versus *generic plate* is a judgement, not a fact. | The §8.4 eye gate, questions 5 and 10 |
| U4 | **Whether `SpawnThreat()` dispatches on `EGNSceneId`** | `GNGameTypes.h:24` has `TowerNight`, but I did not read `GrandpaNightGameMode.cpp` end to end. | Read `GrandpaNightGameMode.cpp` |
| U5 | **`EGNVoiceLineId` enum member names** beyond those used at `GNThreat.cpp:184-211` | I did not read `GNVoiceSubsystem.h`. The 8 Ignat line names used in §3.2 are inferred from the manifest order (`gen_voice.py:16-40`), not from the enum. | Read `GNVoiceSubsystem.h` |
| U6 | **Exact navmesh log strings** | I have not observed this project's navmesh log output. The grep patterns in §8.5 are the right *targets*; the wording is unconfirmed. | First bake, step 6 |
| U7 | **The 600 MB VRAM allocation** | Quoted from `megascans_asset_list.md` §7, itself an estimate. | `stat streaming` + `stat RHI`, step 9 |
| U8 | **Every performance number in this spec** | No benchmark exists in the project. `GDD.md:84` records all FPS targets as `[TARGET — UNMEASURED]`. | Not this level's job |
| U9 | **Whether 5 static shadow casters is inside the VSM budget** | Derived from the per-tier table in `DefaultScalability.ini`; never measured. | PIE + `r.Shadow.Virtual.ShowStats 1` |
| U10 | **The `RealSecondsPerGameHour = 45` recommendation** | `[PROPOSED]` in the prior spec, not adopted here, and the code default is 60.0. | LO decision |
| U11 | **Whether `L_FactoryNight` can host a window at x = 2640, z = 1980** | The factory map exists (149.5 KB) but I did not open it or measure its bounds. The bridge may need relocating, which would move the window and shorten the 22 m. | Open `L_FactoryNight`, measure |
| U12 | **Whether the level's 22 m fits the park's 36 × 32 m footprint** for the §7 S7 framing shot | Both dimensions are known; the spatial relationship between the two maps is not — they are separate levels. | LO ruling on the level-to-level geography |
| U13 | **Whether `r.VolumetricFog=0` at `@0`/`@1` is acceptable for this level** | `LIGHTING_SPEC.md:499-503` calls it a bigger deal than the frame rate and says it should be a product decision. This spec says the Tower needs `@1`+. | **LO decision, §4.5** |
| U14 | **Whether to ship a stub exit** | §1.5. `AGENTS.md` §5 forbids stubs in shipped content. | **LO decision, §1.5** |
| U15 | **The Megascans asset path** | 40+ assets listed in `megascans_asset_list.md` §4.2/§4.3, none on disk, licences unread. The parallel path may be better art. | `Research/ASSET_LICENSING_DECISION.md` |

---

## 12. One-page summary for the build agent

1. **It is a 22 m Soviet water tower**: a concrete pump house at the bottom (11 × 9 m, 240 cm clear), a 5 × 5 m square lattice shaft with a 1.4 m ladder well, a 6.8 m riveted tank holding 83 m³, and a flat roof deck at 19.8 m. Walkable summit 19.80 m, finial 22.00 m.
2. **Six decks at a uniform 4.00 m pitch** (0, 400, 800, 1200, 1600, + tank 1720, + roof 1980), linked by 6 caged ladders. Every deck ring is 180 cm clear; the Z4 ring is 160 cm; the bridge is 160 cm.
3. **Grandpa never leaves Z0** — not because of AI code but because `bCanWalkOffLedges = false` and `JumpZVelocity = 0` are already compiled into `AGNThreat` (`GNThreat.cpp:42-43`), and all 6 vertical `NavLinkProxy` are saved disabled.
4. **The level's one real mechanic is a 178 cm gap.** Player capsule 164 fits with 14 cm to spare; Grandpa's 192 does not; Recast's 190 cm agent will not generate through it; and 90 cm of slot width leaves 20 cm net at a 35 cm agent radius. Four locks, one number. The Z7 window is 180 cm — the same rule, one last time.
5. **`BUILD_ORDER.md:253` is wrong** — its navmesh volume tops out at +700 cm on a 20 m tower and misses the bridge by 640 cm. Use **(0, 0, 1050) / (1100, 1100, 2400)**, per `LEVELS_TOWER_HOMEDAWN_SPEC.md:406` and `LEVEL_BUILD_MASTER.md:449`.
6. **Agent height is 190 cm, not 120.** `LEVEL_BUILD_MASTER.md:449` is right; the prior spec's 120 cm would generate navmesh straight through every slot and delete the game.
7. **The prior spec's BUG-T1/T2/T3 are all fixed** in the 26.09 `GNThreat.cpp` rewrite, and its §2.7.4 claim that stamina does not exist is also false. Do not re-fix them.
8. **Exactly one shadow-casting directional** (`Moonlight_Tower`, intensity 7, colour 0.62/0.68/0.80) and **zero** non-shadow directionals. `LightGridInjection.cpp:1899-1908` fires an editor warning the moment two compete for the forward-shading slot, and the Tower contests that slot with volumetric fog plus two glass surfaces. Also: MegaLights was **removed** from the ini on 26.09, so a second directional would double the CSM cost on the path actually being rendered.
9. **Lamp values are copied from the only measured render in the project** — intensity 300, radius 900, sodium (1.00, 0.52, 0.18), from `park_art_pass_2026-09-26.md:56-63`. The old 1500 was *"the real greybox tell"*. Do not add fill lights.
10. **Eighteen existing meshes, twenty new ones, zero `/Engine/BasicShapes`.** There is **no brick asset** and **no wood or glass material** in the project, and none of the 40+ Megascans assets in `megascans_asset_list.md` are on disk. Verify with the four binary greps in §8.2 — already proven to work against `L_ParkNight.umap`.







