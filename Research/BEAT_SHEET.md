# BEAT SHEET — Night with Grandpa / Ночь с Дедом

> **Purpose / Цель:** the whole game's narrative timeline in one place, executable by an agent who has never read the 16 KB of Russian design prose. Companion docs: `CUTSCENE_SPECS.md` (todo #9 part 1), `CHASE_SPECS.md` (todo #9 part 2), `CAP_HOOD_RULING.md` (the finale contradiction).
>
> **Status of this document:** every GDD claim is quoted with its line number. Everything I derived is marked `[PROPOSED]`. Anything I could not find is marked `NOT IN GDD`. **This is a proposal document. It does not override `GDD.md` and it does not edit it.**

**Author:** Agent 7, wave 2 (2026-09-25). Succeeds the `LEVELS_TOWER_HOMEDAWN_SPEC.md` author (same slot, earlier wave).

---

## 0. Verification basis / Основание проверки

| Source | What was read | Note |
|---|---|---|
| `E:\GNight\GDD.md` | **168 lines, read in full** | The file is 168 lines, not the 128 the earlier spec recorded. Design document of record. |
| `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md` | 984 lines; §2.7, §2.9, §3.1–§3.9, §4.5, §5, §7 | Level-side design. **I defer to it wherever we overlap.** |
| `Audio/Voice/subtitles.json` | 200 lines, **all 22 entries quoted verbatim** | The only legal source of dialogue. |
| `Source/GrandpaNight/` | `GNCharacter.{h,cpp}`, `GNVoiceSubsystem.{h,cpp}`, `GrandpaNightGameMode.{h,cpp}` | For the clock reconciliation and the stamina conflict. |
| `Content/` | full census, 16 files | See §7. |
| `AUDIO_SOURCES.md` | lines 38, 50, 66–103 | CPML status, Sangam quarantine. |

---

## 1. Premise / Завязка (3 sentences)

GDD §1 (`GDD.md:15,17,19`):

> **RU:** Одиннадцатилетний **Игнат** остаётся на ночь у бабушки — старый жилой массив на окраине города, где фонари не горели уже третий год. Бабушка уходит на смену в ночную аптеку и оставляет ему три вещи: ключ от квартиры, бутерброды и **старый фонарик её покойного мужа**. / «Если дедушка проснётся — не шуми. Он всегда ходит, когда дождь». / Игнат думает, что это шутка. До полуночи. Пока в парке напротив не начинает скрипеть мокрая детская карусель — в такт шагам, которых не видно.

**EN gloss:** An eleven-year-old, Ignat, is left alone for the night at his grandmother's flat in a Soviet housing block where the streetlights have been dead for three years. His grandmother leaves him a key, sandwiches, and **her late husband's old flashlight**, with one instruction: *if Granddad wakes up, don't make noise — he always walks when it rains.* Ignat thinks it's a joke. Right up until midnight, when the wet children's carousel across the park starts creaking — **in time with footsteps nobody can see.**

That is the whole premise. Three sentences, and the last one contains the entire game: *a sound with no visible source.*

---

## 2. The loop / Ядро лупа

GDD §2 (`GDD.md:37`), verbatim:

> **RU:** **Цикл:** СЛУШАЙ → ОЦЕНИ → ДВИГАЙСЯ/ЗАМРИ → ОБОРОНЯЙСЯ → ПОВТОР, до 6:00.
> **EN:** LISTEN → ASSESS → MOVE/FREEZE → DEFEND → REPEAT, until 6:00.

### 2.1 The five verbs

| # | Verb | GDD | Input | Code | Status |
|---|---|---|---|---|---|
| 1 | **LISTEN** — stand still, world narrows, his steps get louder and *directional* | `GDD.md:39` | hold **Ctrl** | `GNCharacter::SetListening` (`GNCharacter.h:69`); runtime key `EKeys::LeftControl` (`GNCharacter.cpp:86`) | ✅ **BUILT** |
| 2 | **MOVE QUIETLY** — every step is a noise event; he hears 40 m; **running (Shift) = 120 m, "почти самоубийство"** | `GDD.md:40` | WASD, **C** to crouch | `EmitFootstepNoise` (`:234`), `FootstepNoiseLoudness = 0.55`, `CrouchedNoiseMultiplier = 0.45`, `FootstepIntervalDistance = 120` cm (`GNCharacter.h:126-133`) | ✅ walk/crouch **BUILT** · ❌ **Shift run NOT BUILT** (see `CHASE_SPECS.md`) |
| 3 | **FLASHLIGHT** — far beam repels; **inside 9 m it is instant charge + jumpscare** | `GDD.md:41` | **F** | `SetFlashlight` (`:165`), `FlashlightIntensity = 26000`, `FlashlightRange = 2400` (`GNCharacter.h:96,100`) | ✅ **BUILT** (behaviour lives in `GNThreat`) |
| 4 | **HIDE** — bushes/locker/under a table; **if he is within 3 m, hold breath (SPACE), there is an air meter** | `GDD.md:42` | **E**, hold **Space** | ❌ **NOT BUILT.** No hide action, no breath-hold, no air meter. `GNCharacter.h` has no such members. | ❌ `NOT IN CODE` |
| 5 | **SURVIVE** — phase 1: reach the entrance door, any time. phase 2: **real 8 minutes to 6:00** | `GDD.md:43` | — | clock: `GrandpaNightGameMode.cpp:52` | ⚠ see §4 |

### 2.2 What the antagonist does

GDD §1 (`GDD.md:24`):

> **RU:** Он охотится **на звук** (слух почти идеален в мокром воздухе — капли разносят шаги, как по барабану). Зрение почти отсутствует: старческая катаракта в обеих глазах, белый туман. Свет для него — не «увидеть», а «обида».
> **EN:** He hunts **by sound** (hearing near-perfect in wet air — the rain carries footsteps like a drum). Vision almost absent: senile cataract in both eyes, white fog. Light, for him, is not "seeing" — it is "insult."

GDD §6 (`GDD.md:128`) fixes the reveal order for the whole game:

> **RU:** Дед всегда сначала звук, потом силуэт, потом лицо. Никогда наоборот.
> **EN:** Grandpa is always first sound, then silhouette, then face. Never the other way round.

**This sentence is a hard constraint on every cutscene in `CUTSCENE_SPECS.md`.** It is the reason `CS_INTRO` never shows his face, and the reason `L_TowerNight` has no face at all.

### 2.3 What kills you

GDD §2 (`GDD.md:45`):

> **RU:** **Смерть:** джампскейр — лицо Деда с antag.png враскачку, белый шум, красный экран, «ИГНАТ, Я СКОВОРОДУ ЗАБЫЛ» — нет. Просто тишина и «дождь продолжается» на чёрном.
> **EN:** **Death:** a jumpscare — Grandpa's face from antag.png filling the screen, white noise, red screen, the mock line "IGNAT, I FORGOT MY SKILLET" — *no.* Just silence and "the rain continues" on black.

The rejected line is part of the design. It is a joke the game decided **not** to make.

### 2.4 What you win with

- **Win phase 1:** the entrance door. `GDD.md:47` — «**Победа фазы 1:** дверь подъезда.»
- **Win the game:** 6:00 in the drying shop. `GDD.md:47` — «**Победа игры:** 6:00 в сушильном цехе.»
- ⚠ **Both of these are Phase-2-era statements.** With §9 and §10 added, the win moved twice. See the phase table below.

---

## 3. Per-phase table

**Phase-numbering warning — a contradiction in the GDD itself, not caught by the earlier spec.**
GDD §1's арка фаз (`GDD.md:27-29`) lists **Фаза 3 = «Утро» (финал)**. GDD §9 (`GDD.md:150`) is headed **«ФАЗА 3 — "ВОДОКАЧКА"»** and GDD §10 (`GDD.md:154`) is **«ФАЗА 4 — "ДОМ"»**. So §1 and §9 both claim to be "Phase 3" and they are different levels. **§9 and §10 supersede §1's phase numbering** — this is the same supersession logic §3 uses for §3-vs-§8, and it is the reading `LEVELS_TOWER_HOMEDAWN_SPEC.md` §8 adopted. **This document adopts it too, for consistency.** Flagged for LO; `GDD.md` §1 was not edited.

| Phase | Level | GDD section | Duration (game hours) | Player goal | Grandfather's goal | Key beat | Fail state | Win condition |
|---|---|---|---|---|---|---|---|---|
| **1 — «Чёрный пруд»** | `L_ParkNight` — **EXISTS** (103,678 B) | §1 Фаза 1 (`GDD.md:27`), §2 | 00:00 → 06:00 nominal. **Real duration: `NOT IN GDD`** — §2.5 says «любое время» (any time) | Cross the park from the bus stop to grandma's entrance door | Walk his round. Hunt by sound | Carousel creaking in time with invisible footsteps (`GDD.md:19`) | Caught → jumpscare → silence + «дождь продолжается» | Reach the entrance door |
| **2 — «Кожзавод №4»** | `L_FactoryNight` — **EXISTS** (75,180 B) | §1 Фаза 2 (`GDD.md:28`), §2 | 00:00 → 06:00. **Real: 8 minutes** — «фаза 2 — реальные 8 минут до 6:00» (`GDD.md:43`) | Reach the drying shop's second floor | Stop walking, **stand and listen**, then charge | The entrance door will not open, and the rain became a downpour — he is inside with you | Caught → jumpscare | 6:00 on the drying-shop floor |
| **3 — «Водокачка»** | `L_TowerNight` — **DOES NOT EXIST** | §9 (`GDD.md:150-152`), §12 CHASE_2 | 00:00 → 06:00 nominal. **Real: `NOT IN GDD`** `[PROPOSED]` 4.5 min (levels spec §2.7.1: `45.0f` s/h) | Climb 7 decks and get through the drying-shop window | Walk the ground floor below. His steps answer through the iron decking | Verticality inverts hearing: **higher = quieter, but the metal screams** | Fall (> 1.5 m) or catch → death | Through the window, into the drying shop |
| **4 — «Дом»** | `L_HomeDawn` — **DOES NOT EXIST** | §10 (`GDD.md:154-156`), §11 CS_FINALE, §2.5 | 00:00 → 06:00. **Real: `NOT IN GDD`** `[PROPOSED]` 8.0 min (levels spec §3.7.1: `80.0f` s/h, = the GDD's own figure) | Hold the door until 6:00, then watch from the window | Stand at the door. Not hunting. **Waiting** | He gets through the door | The door holds to 6:00 |
| **— — —** | — | §1 Фаза 3 «Утро (финал)» (`GDD.md:29`) | — | **SUPERSEDED by Phase 4.** §1's Phase 3 and §9's Phase 3 are different levels. | — | — | — | — |

### 3.1 Phase-by-phase, what changes

**Phase 1 → 2: he stops talking and starts standing still.**
`GDD.md:28` — «Дед меняет тактику: меньше ходит, больше **слушает стоя** — и рывками.» / *"Grandpa changes tactics: walks less, listens while standing — and in charges."*
Also `GDD.md:28`: «Фонарик тут почти бесполезен (всё отражается в лужах и маскирует) — приходится идти на слух.» / *"The flashlight is nearly useless here (everything reflects in the puddles and masks) — you have to go by ear."* The player's best tool is deliberately taken away between phases 1 and 2.

**Phase 2 → 3: the threat moves from horizontal to vertical.**
`GDD.md:152` — «Дед-эндоскелет ходит ВНИЗУ — его шаги отзываются в железных настилах (дождь барабанит по крыше — вся башня гудит). Механика высоты: чем выше Игнат, тем тише он для Деда, но металл выдаёт скрипом.» / *"The endoskeleton walks BELOW — his steps answer in the iron decking (rain drums on the roof — the whole tower hums). Height mechanic: the higher Ignat is, the quieter he is to Grandpa, but metal gives you away with creaking."*

**Phase 3 → 4: the goal inverts from *reach* to *hold*.**
`GDD.md:156` — «Зеркальный геймплей Фазы 1» / *"Mirrored gameplay of Phase 1."* Levels spec §3.3 has the full mirror table; I do not restate it. The one-line version: **Phase 1 is "get to the door", Phase 4 is "keep the door".**

---

## 4. The 8-vs-6-minute reconciliation

**This is a live contradiction between the GDD and the code, and it is not a rounding error — it is 33%.**

### 4.1 The two claims, quoted

**GDD §2.5 (`GDD.md:43`), verbatim:**
> **RU:** **Дожить:** фаза 1 — дойти до подъезда (любое время); **фаза 2 — реальные 8 минут до 6:00** (шкала ночи, часы на экране).
> **EN:** **Survive:** phase 1 — reach the entrance (any time); **phase 2 — real 8 minutes to 6:00** (night scale, clock on screen).

**Code, verbatim:**
```
GrandpaNightGameMode.h:33    float RealSecondsPerGameHour = 60.0f;
GrandpaNightGameMode.cpp:52   CurrentGameHour += DeltaSeconds / RealSecondsPerGameHour;
GrandpaNightGameMode.cpp:55   if (CurrentGameHour >= 6.0f)
GrandpaNightGameMode.cpp:57       FinishNight(true);
```

`6 game hours × 60.0 s/h = 360 s = 6.0 real minutes.`

**To get 8 minutes: `RealSecondsPerGameHour = 80.0f`.** (`6 × 80 = 480 s`.)

### 4.2 Which is authoritative

| | Verdict |
|---|---|
| For **intent** | **GDD §2.5 wins.** 8 minutes is the design document of record, stated as a hard figure, with a UI reason attached («шкала ночи, часы на экране» — there is a night scale and a clock on screen, which needs enough length to be read). `60.0f` is a round placeholder that was never tuned. |
| For **what ships today** | **The code wins**, because nothing overrides it. A player in `L_ParkNight` right now gets 6 minutes. |
| Phases 1 / 3 / 4 | **Neither claims anything.** The GDD gives a duration for **phase 2 only**. Phases 3 and 4 were added later (§9, §10) and no duration was ever specified. `[PROPOSED]`: Tower 4.5 min, Home 8.0 min (levels spec §2.7.1, §3.7.1). |

### 4.3 The bug this exposes — worse than the 33%

`RealSecondsPerGameHour` is a **per-GameMode-instance `UPROPERTY`**, and `CurrentGameHour >= 6.0f → FinishNight(true)` runs in **every level that uses the GameMode**. There is **no per-level gate** on whether the clock runs.

Consequence, stated plainly: **with the default GameMode, Phase 1 "wins" after 6 minutes by standing still.** GDD §2.5 says Phase 1's win condition is reaching the door *at any time* (`GDD.md:43`) — i.e. the clock is *not* the win condition in Phase 1. As written, it is.

**What the code would need** `[PROPOSED]`, three items, no new classes:

1. **Per-level `RealSecondsPerGameHour` override.** The levels spec §4.3 already requires `BP_GrandpaNightGameMode_Tower` / `_Home` for proximity tiers and threat class. `RealSecondsPerGameHour` is a `float` member at `GrandpaNightGameMode.h:33` — **it is editable per GameMode BP with no recompile.** So: `_Factory` = `80.0`, `_Tower` = `45.0`, `_Home` = `80.0`.
2. **A `bNightClockRuns` flag, defaulting per level.** Phase 1 must not award a win at 6:00. Cheapest form: reuse the existing shape of `bNightOver` (`GrandpaNightGameMode.cpp:46`) with a second `bool` that gates only the `CurrentGameHour >= 6.0f` branch at `.cpp:55`. `OnGameHourPassed` (`GrandpaNightGameMode.h:65`) should keep firing in Phase 1, because `L_HomeDawn`'s dawn track is driven by it (levels spec §3.4.3) — **do not gate the hour callback, gate only the win.**
3. **A separate Phase-1 exit.** `FinishNight(true)` at the door is already the right shape (`GrandpaNightGameMode.cpp:98-114`); it just needs a level-appropriate caller, e.g. a trigger volume at the door, instead of a timer. `[PROPOSED]` — **`NOT IN GDD`**: the GDD never says what *ends* Phase 1 mechanically.

⚠ Levels spec §7.1 item 5 already flags that `OnGameHourPassed` has **never been observed firing in PIE**. The dawn track inherits that uncertainty. Do not sign off dawn keyframes on a document.

---

## 5. Tone arc

Every cell quotes the GDD's own Russian, with an English gloss. **The player is supposed to feel the thing in the right column.**

| Phase | GDD's own words | What the player must **feel** |
|---|---|---|
| **1 — Park** | «Пока в парке напротив не начинает скрипеть мокрая детская карусель — **в такт шагам, которых не видно**» (`GDD.md:19`) | *A rhythm with no visible cause.* Curiosity, not fear. He is still deciding this is a joke. |
| | «Дед уже вышел на свой обход» (`GDD.md:27`) — *he is already out on his round* | **Routine, not malice.** The first enemy beat is a schedule. |
| | «Дождь — серебро Nanite-капель в свете фонаря» (`GDD.md:128`) | Beauty, and it is on your side — the rain hides *you* (`GDD.md:40`). |
| **2 — Factory** | «Игнат бежит внутрь, **потому что дверь подъезда не открывается**, а дождь стал ливнем» (`GDD.md:28`) | *The trap closed behind you and you chose it.* Relief as defeat. |
| | «Фонарик тут почти бесполезен … приходится **идти на слух**» (`GDD.md:28`) | **Blindness.** Your best tool is gone; you are down to ears. |
| | «меньше ходит, **больше слушает стоя**» (`GDD.md:28`) | Stillness as dread. The absence of sound is the threat. |
| **3 — Tower** | «дождь барабанит по крыше — **вся башня гудит**» (`GDD.md:152`) | Vertigo and disorientation — you cannot tell where he is because the building is loud. |
| | «**чем выше Игнат, тем тише он для Деда, но металл выдаёт скрипом**» (`GDD.md:152`) | Earned relief, one bad step at a time. Safety is a surface property. |
| | §6: sound → silhouette → face, **never the reverse** (`GDD.md:128`) | **Anticipation without resolution.** You get two thirds of him for three whole phases. |
| **4 — Home** | «дом **защищает** Игната знакомыми звуками, **но** Дед входит через подъезд» (`GDD.md:156`) | **Betrayal by the safe room.** The reversal is the point. |
| | «фонарик = смотреть в глазок, **но Дед видит свет**» (`GDD.md:156`) | The dilemma inverted: your only information channel is the one that gets you caught. |
| **Finale** | «**на секунду это снова просто старик**, который шёл проверять карусели. Он уходит в дождь» (`GDD.md:29`) | **Grief, not relief.** The win is that he stops. |
| **Theme** | «Ужас не от злого существа, а **от места, которое любило человека и не заметило, что он умер**» (`GDD.md:31`) | The thesis. The antagonist is a **habit**, and the player has been living inside it. |

**One line for the whole arc** `[PROPOSED]`: the game gets quieter, wider, and higher as it gets more dangerous, and then it gets *warm* at the exact moment it becomes safe. **The horror is a spiral that unwinds into a morning.**

---

## 6. The dawn — `[PROPOSED]`, needs visual sign-off

### 6.1 The gap, stated honestly

**GDD §6 is the art-direction section and it has no dawn in it.** Verbatim, in full (`GDD.md:128`):

> **RU:** Ночь без луны. Единственные цвета: натриевые окна (оранж) и аварийка киоска (красный). Дождь — серебро Nanite-капель в свете фонаря. Дед всегда сначала звук, потом силуэт, потом лицо. Никогда наоборот.
> **EN:** Night without a moon. The only colours: sodium windows (orange) and the kiosk's emergency light (red). Rain is silver Nanite droplets in the flashlight beam. Grandpa is always first sound, then silhouette, then face. Never the reverse.

**Every sentence describes night.** There is no dawn palette, no sunrise colour, no key light temperature, no fog density, nothing. Levels spec §3.4.1 found the same thing independently and said it plainly: *"This is a gap, not an omission on my part."*

**What the dawn must be derived from instead** — two sources, neither a palette:
- GDD §10's *tone* (`GDD.md:156`): the finale must be **"sad rather than scary"** — the levels spec's reading, and I agree with it, because «на секунду это снова просто старик» is a line about tenderness.
- Megascans §6, per levels spec §3.4.1: phase 4 is *"a low-saturation warm gradient, not a colour scheme you get for free"*, and §5.1: *"this is the only level where the palette inverts."*

### 6.2 `[PROPOSED]` six-stage dawn ramp

**I adopt the levels spec §3.4.1 ramp verbatim and extend it with the concrete keyframe values from §3.4.3**, so there is one number table instead of two. **I am not inventing a rival ramp.** Consistency with the level spec is worth more than novelty here.

| Key | Game hour | Sky / sun colour | Sun pitch | `L_Skylight` intensity | `L_Skylight` colour | Fog | Feel (EN) |
|---|---|---|---|---|---|---|---|
| **0** | 00:00 | Deep blue-black, moonless. Only the dead sodium lamp. | — | 0.02 | `(0.02, 0.03, 0.06)` | 0.02 | still Phase 3 |
| **1** | 02:00 | Cold desaturated grey-blue | — | 0.05 | `(0.08, 0.10, 0.16)` | 0.01 | the colour drains |
| **2** | 04:00 | Blue, low contrast, first directional light | **-8°** | 0.35 | `(0.35, 0.42, 0.60)` | **0.0** | *"still dark out"* |
| **3** | 05:00 | Pale gold at the horizon | **-2°** | 0.8 | `(0.85, 0.72, 0.58)` | **0.0** | **the turn** |
| **4** | 05:30 | Warm gold, long shadows down the courtyard | **+3°** | 1.1 | `(0.94, 0.80, 0.64)` | **0.0** | *"morning"* |
| **5** | 06:00 | Full warm, window bloom | **+8°** | 1.6 | `(1.0, 0.86, 0.70)` | **0.0** | safe |

Rows 0–5 at hours 0/2/4/5/6 are the levels spec's, unchanged. **Key 4 is my addition** — the levels spec jumps 4→5 straight from key 3, and a 3-hour jump (05:00→06:00) across a 90-second finale is a hole, not a ramp. Key 4 is that hole filled. **Marked `[PROPOSED]`; the values are interpolated, not sourced.**

**Carry forward from levels spec §3.4.3, unchanged, because it is the best idea in the level:**
> **RU (my gloss):** «Вестибюльная натриевая лампа — первая, где игрок был, и последняя, которая гаснет. **Дом темнеет — в этот момент игрок понимает, что ночь кончилась.**»
> The vestibule sodium lamp is the first light you stood under and the last one to die. **The house going dark is the moment the player realises the night is over.** A light cue doing narrative work. `[PROPOSED]` sequence: on / on / on / **fading** / **off**.

### 6.3 What this needs, and what would make it wrong

- **`[PROPOSED]` — requires LO's sign-off against a rendered frame, not against this document.** Levels spec §7.1 item 4 says the same. A palette approved in Markdown is not an approved palette.
- **Separate Post Process Volume, blended by Sequencer.** Levels spec §3.4.1: *"Do not try to get dawn by re-grading a night setup."* A night volume pushed warm is the failure mode.
- ⚠ **No fog in Phase 4** (all four Megascans §6-derived rows above). Phase 4 is the only fog-free level.
- ⚠ **The single most likely technical surprise:** `r.MegaLights.EnableForProject=True` and the MegaLights tooltip (`RendererSettings.h:651`) states it *"does not support Directional Lights."* The dawn sun **is** a DirectionalLight. Mixed path, never run in this project. Levels spec §7.3 item 12. **This is a build-and-measure item, not a design item.**

---

## 7. Asset reality check / Что реально есть

Full census of `E:\GNight\Content` — **16 files total.**

| Class | Count | Present |
|---|---|---|
| `.uasset` | **13** | `GN_Grandpa` (77.4 MB skeletal mesh), `antag_face_4k` (12.4 MB), `antag_eye_mask_4k`, `GN_Face`, `GN_Metal`, `GN_Cloth` (all ~5–20 KB), `GN_Grandpa_Skeleton`, `GN_Grandpa_PhysicsAsset`, 4 × `GN_Grandpa_Anim_GN_Endo_GN_{Idle,Walk,Charge,Grab}`, `BP_Threat` |
| `.umap` | **3** | `GrandpaNight/Maps/L_ParkNight` (103,678 B), `GrandpaNight/Maps/L_FactoryNight` (75,180 B), **stray** `L_ParkNight.umap` (41,103 B, root, template leftover — levels spec §6) |

**Absent, and required by the phases above:** `L_TowerNight.umap`, `L_HomeDawn.umap`, **any Level Sequence**, **any MetaSound cue**, any Niagara system (rain), any UMG widget (HUD, subtitles, menus), any `ReverbVolume`, any `Material` for level surfaces, any `MaterialParameterCollection`.

**2 of 4 levels exist. 0 of 3 cutscenes exist. 0 of 2 chases exist.** Todo #9 is pure spec. `CUTSCENE_SPECS.md` and `CHASE_SPECS.md` carry the dependency lists.

**Also absent:** the `Wetness` MPC the Home depends on (levels spec §4.6), and all 25 footstep groups (GDD §5: «**Отсутствуют полностью:** ветер, **25 групп шагов**, слой шёпота, stingers» — `GDD.md:124`).

---

## 8. The one sentence the game is about

GDD §1, closing (`GDD.md:31`):

> **RU:** Ужас не от злого существа, а от места, которое любило человека и не заметило, что он умер.
> **EN:** The horror is not of an evil creature, but of a place that loved a man and did not notice that he died.

Everything in the beat sheet is a delivery mechanism for that. **If a beat does not serve it, cut the beat.** That is the test `CUTSCENE_SPECS.md` applies to every shot it proposes, and it is the test the cap/hood ruling (`CAP_HOOD_RULING.md`) applies to the finale.

---

## 9. UNVERIFIED / NOT IN GDD register

| # | Item | Status |
|---|---|---|
| 1 | Duration of Phase 1 | `NOT IN GDD` — «любое время» (`GDD.md:43`) is not a duration |
| 2 | Duration of Phase 3 | `NOT IN GDD` |
| 3 | Duration of Phase 4 | `NOT IN GDD` (the 8 min in §2.5 is attached to Phase **2**) |
| 4 | Dawn palette, all of it | `NOT IN GDD`. §6 is night-only. §6 above is `[PROPOSED]`. |
| 5 | Sun angles, sky colours, fog density | `NOT IN GDD`. All `[PROPOSED]`, all inferred. |
| 6 | **Phase numbering** — §1's «Фаза 3 = Утро/финал» vs §9's «Фаза 3 = Водокачка» | **Contradiction inside the GDD.** §9/§10 adopted. `GDD.md` not edited. |
| 7 | What mechanically *ends* Phase 1 | `NOT IN GDD`. §2.5 states the win but not the trigger. |
| 8 | Level for `CS_MIDPOINT` | **Ambiguous.** GDD §11 says «рассветный проблеск в цехе» and §9 ends at that shop. Assigned post-Tower by implication only. Levels spec §7.1 item 6. **Unresolved by me too** — see `CUTSCENE_SPECS.md` §5. |
| 9 | Phase-3 win wording | §1 Фаза 2's win is «6:00 в сушильном цехе» (`GDD.md:47`) but §9's Phase 3 win is *through the window into* that shop. **The 6:00 win and the Tower are not reconcilable as written** — the levels spec's Reading A resolves it by moving the 6:00 to Phase 4. I adopt Reading A; it is a `[PROPOSED]` interpretation, not a GDD statement. |
| 10 | Whether the 4 levels stream as one run or as separate map loads | `UNVERIFIED` — levels spec §7.2 item 10. Decides whether per-level VRAM ceilings are real. |
| 11 | `OnGameHourPassed` firing in PIE | `UNVERIFIED` — levels spec §7.1 item 5. Never observed. The dawn track rides on it. |
| 12 | The dark mouth-interior cavity | **Not found in any Research doc I read** — grepped all `Research/*.md` for `cavity`/`полост`; only wrinkle-bump matches. Stated as owed by todo #16 in my brief; **I could not corroborate it on disk.** Treat as `UNVERIFIED`. |

---

*End of `BEAT_SHEET.md`. Written 2026-09-25 by Agent 7 (wave 2). `GDD.md` was **not** edited. No `Source/`, `Config/`, `Content/`, `Audio/`, or `.uproject` file was touched. No editor, Blender, REAPER, UBT build, llama-server, or ask-eyes was launched.*
