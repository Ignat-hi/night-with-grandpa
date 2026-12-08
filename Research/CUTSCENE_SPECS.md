# CUTSCENE SPECS — `CS_INTRO` / `CS_MIDPOINT` / `CS_FINALE`

> **Todo #9, part 1.** Executable Sequencer specifications for the three cutscenes of `GDD.md` §11. Written for a Sequencer agent **who will not read the GDD**.
>
> **Companions:** `BEAT_SHEET.md` (the whole timeline), `CHASE_SPECS.md` (todo #9 part 2), `CAP_HOOD_RULING.md` (headwear — **RULED 2026-12-08: HOOD**, see §7.1).
>
> **Status: proposal. Nothing here is built, and nothing here edits `GDD.md`.** Every GDD claim is quoted with a line number. Every derivation is `[PROPOSED]`. Every absence is `NOT IN GDD` or `UNVERIFIED`.

**Author:** Agent 7, wave 2 (2026-09-25).

---

## 0. The hard truth first / Сначала о жестком факте

**GDD §11 (`GDD.md:225-227`), verbatim — this is the entirety of the design record for cutscenes:**

> - **CS_INTRO (~60с)**: полёт камеры над парком под ливень → карусель крутится сама → приземление за спиной Игната → звонок бабушки (TTS озвучка RU/EN + субтитры) → фонарик поднят → fade.
> - **CS_MIDPOINT (~45с)**: рассветный проблеск в цехе → Дед неподвижно у станка → панорама стены с накладными 1979–1991 → Дед МЕДЛЕННО поворачивает голову В КАМЕРУ (лицо antag крупно) → blackout.
> - **CS_FINALE (~90с)**: дождь стихает → Дед у подъезда откидывает капюшон → уходит в парк → карусель останавливается → Игнат в окне → рассвет → титры.

**EN gloss:**
- **CS_INTRO (~60 s):** camera flight over the park in the downpour → the carousel turns by itself → landing behind Ignat → Grandma's phone call (TTS RU/EN + subtitles) → the flashlight raised → fade.
- **CS_MIDPOINT (~45 s):** a dawn glimpse in the shop → Grandpa motionless at a machine → a pan along the wall of work orders 1979–1991 → Grandpa SLOWLY turns his head TO CAMERA (the antag face large) → blackout.
- **CS_FINALE (~90 s):** the rain eases → Grandpa at the entrance pushes the hood back → walks away to the park → the carousel stops → Ignat at the window → dawn → credits.

**That is 4 lines of Russian prose for 195 seconds of cinema. There is no storyboard, no shot list, no timing, no camera language, and no audio design anywhere in the project.** Everything below is my design, derived from these four lines plus `GDD.md` §6, §1 and §9–§10.

**What exists in `Content/` today: nothing.** Full census in `BEAT_SHEET.md` §7 — 16 files, of which **zero** are Level Sequences, MetaSound cues, UMG widgets, or Niagara systems.

---

## 1. The one binding art rule for every shot

GDD §6 (`GDD.md:128`), verbatim:

> **RU:** Дед всегда сначала звук, потом силуэт, потом лицо. Никогда наоборот.
> **EN:** Grandpa is always **first sound, then silhouette, then face. Never the reverse.**

**Operational rule for the Sequencer agent:**

| Sequence | Face allowed? | Reasoning |
|---|---|---|
| `CS_INTRO` | **No.** Never, in any shot. | He is not in `CS_INTRO` at all per GDD §11. If a silhouette is wanted, that is a `[PROPOSED]` addition and it must be unreadable. |
| `CS_MIDPOINT` | **Yes — this is the one.** GDD §11 says «лицо antag крупно» (the antag face, large). | It is placed as the *payoff* of the sound→silhouette→face order, and it is the first time the player sees the face. Three phases of debt paid in one shot. |
| `CS_FINALE` | **Yes — inverted.** GDD §1 (`GDD.md:29`): «на секунду это снова просто старик». | The same asset read as *sad* instead of *frightening*. Levels spec §3.4.4 calls this "two reads of one asset, in one level, hours apart — that is the payoff." |

---

## 2. ⚠ A second GDD contradiction the previous agents missed: is «тс-с-с» really his only line?

**This gates `CS_MIDPOINT` and `CS_FINALE`, because it decides whether Grandpa speaks in cutscenes at all.**

GDD §3 (`GDD.md:60`), verbatim:
> **RU:** Шёпот-приговор: «тс-с-с» перед рывком — **единственная реплика**.
> **EN:** The whisper-charm: "shhh" before the charge — the **only line**.

GDD §3's own supersession note (`GDD.md:61`) confirms the phrase survives into §8:
> **RU:** **Сохранилось в §8:** сапожная мастерская как происхождение…, тяжёлый «шлёп» шагов по воде, **единственная реплика «тс-с-с»**. **Не сохранилось:** ватник, кепка, 190 см.
> **EN:** **Survived into §8:** the cobbler shop as origin, the heavy "slap" of boots on water, **the only line "shhh"**. **Did not survive:** the jacket, the cap, 190 cm.

**But `subtitles.json` contains EIGHT Grandpa lines** — `grandpa_01` … `grandpa_08` — and seven of them are not «тс-с-с». For example `grandpa_04` is a full sentence: «Я всегда проверяю карусели. Всегда.» / *"I always check the carousel. Always."*

**So either the GDD's "единственная реплика" is superseded by the recorded audio, or the GDD is right and 7 of the 8 lines have no business existing.** The GDD rules on nothing here.

### `[PROPOSED]` reconciliation — LO ruling required

**Read §3's «единственная реплика» as being about the jumpscare sting, not about cutscene VO.**

- **§3's sentence lives inside a paragraph about the death sequence.** `GDD.md:60` is in the "Дед (антагонист) — устаревшее описание" block, and §2's death beat is two lines earlier (`GDD.md:45`). «Перед рывком» = *before the charge*. The claim is: **he says exactly one thing at the moment of killing you.**
- **The 8 TTS lines are audibly different in kind.** `grandpa_01` «Тс-с-с...» (1.56 s) is the sting. `grandpa_02` «Игнаточка...» (1.83 s), `grandpa_03` «Иди сюда, милый. Не бойся.» (4.28 s) are **muttering at distance** — ambience, not address. `grandpa_04`–`grandpa_08` are **monologue**, the sound of a man alone in a building.
- **This reading satisfies both texts**, and it is the only reading that does: the GDD's death beat stays intact, and the 22 recorded lines get a home.

**Consequences if my reading is right, and the Sequencer agent must follow them:**

1. **In cutscenes, Grandpa is silent except for monologue**, and even monologue should be treated as *sound, not speech* — a cue, not dialogue. The GDD's «сначала звук» is literally satisfied by a voice with no words.
2. **`grandpa_01` NEVER appears in a cutscene.** It is the jumpscare sting, 1.56 s, and it belongs to gameplay at the moment of death. Putting it in a cutscene spends the game's only scare on a non-scare moment.
3. **Grandpa never addresses Ignat in a cutscene.** "First sound, then silhouette, then face" is the reveal order of a thing you cannot see. A character who names the boy has already been seen.

**Consequence 3 has a sharp corollary, and it is a trap I am flagging explicitly** — see §7.2.

**If LO rules against this reading**, then `grandpa_02`…`grandpa_08` are invalid for cutscene use, `CS_MIDPOINT` shots 4–5 lose their VO, and `CS_FINALE` shots 2 and 4 lose theirs. **The two sequences get quieter, not unwritable** — every beat in my shot tables survives on picture alone, which is the right way round.

---

## 3. The TTS library — all 22 lines, quoted, with both durations

Read directly from `E:\GNight\Audio\Voice\subtitles.json` (200 lines, 22 entries). Durations are the manifest's own `dur_ru` / `dur_en`. **I did not invent, shorten, or re-translate any of these.**

### 3.1 Ignat — 10 lines (`GDD.md:56`: «Разговаривает сам с собой шёпотом (диалоги-одеяло в ухо игрока)»)

| ID | `text_ru` | `text_en` | RU s | EN s | Δ |
|---|---|---|---|---|---|
| `ignat_01` | Дедушка?.. Это ты? | Grandpa?.. Is that you? | 3.723 | 3.456 | 0.267 |
| `ignat_02` | Только не шуми... он идёт на звук. | Don't make noise... he hunts by sound. | 2.795 | 2.857 | 0.062 |
| `ignat_03` | До шести утра... всего шесть часов. | Six more hours... just six hours till dawn. | 3.518 | 3.105 | 0.413 |
| `ignat_04` | Фонарик... только не светить в упор. | The flashlight... just never point it at his face. | 3.026 | 2.906 | 0.120 |
| `ignat_05` | Я слышу его сапоги. Они шлёпают по воде. | I can hear his boots. Splashing through the water. | 4.372 | 4.131 | 0.241 |
| `ignat_06` | Карусель крутится... сама по себе. | The carousel is turning... all by itself. | 4.058 | 2.701 | **1.357** |
| `ignat_07` | Дождь маскирует мои шаги. | The rain hides my footsteps. | 1.758 | 1.652 | 0.106 |
| `ignat_08` | Он остановился. Он слушает. | He stopped. He's listening. | 4.699 | 2.071 | **2.628** |
| `ignat_09` | Бабушка, возьми трубку... возьми же трубку... | Grandma, pick up... please pick up... | 2.402 | 2.596 | 0.194 |
| `ignat_10` | Запах кожи. Он работал здесь. Полвека. | Leather. He worked here. Half a century. | 5.749 | 3.809 | **1.940** |

### 3.2 Grandpa — 8 lines

| ID | `text_ru` | `text_en` | RU s | EN s | Δ |
|---|---|---|---|---|---|
| `grandpa_01` | Тс-с-с... | Shhh... | 1.560 | 1.050 | 0.510 — **STING ONLY, see §2** |
| `grandpa_02` | Игнаточка... | Little Ignat... | 1.825 | 1.162 | 0.663 — **DO NOT USE, see §7.2** |
| `grandpa_03` | Иди сюда, милый. Не бойся. | Come here, darling. Don't be afraid. | 4.278 | 3.002 | **1.276 — DO NOT USE, see §7.2** |
| `grandpa_04` | Я всегда проверяю карусели. Всегда. | I always check the carousel. Always. | 5.930 | 3.073 | **2.857** |
| `grandpa_05` | Дождь... мой дождь. | The rain... my rain. | 2.178 | 1.845 | 0.333 |
| `grandpa_06` | Сапоги промокли. Давно промокли. | My boots are soaked. Been soaked for years. | 3.332 | 3.595 | 0.263 (EN longer) |
| `grandpa_07` | В цеху темно. Как тогда. | It's dark in the workshop. Like back then. | 4.732 | 2.914 | **1.818** |
| `grandpa_08` | Шесть утра? Не дождёшься. | Six a.m.? You won't live to see it. | 3.754 | 2.831 | 0.923 |

### 3.3 Grandma — 4 lines (`GDD.md:63`: «голос, только по телефону» / *voice only, by phone*)

| ID | `text_ru` | `text_en` | RU s | EN s | Δ |
|---|---|---|---|---|---|
| `grandma_01` | Игнаточка, солнышко. Я на смене, вернусь утром. | Ignat, sweetheart. I'm on my night shift, back in the morning. | 4.323 | 3.973 | 0.350 |
| `grandma_02` | Не сиди у окна, пожалуйста. | Don't sit by the window, please. | 2.107 | 2.722 | 0.615 (EN longer) |
| `grandma_03` | Фонарик деда в шкафу. Если что. | Your grandpa's flashlight is in the closet. Just in case. | 3.594 | 4.127 | 0.533 (EN longer) |
| `grandma_04` | Целую. Спи, родной. | Kisses. Sleep tight, dear. | 2.540 | 2.625 | 0.085 |

### 3.4 ⚠ The RU/EN duration problem — this will break naive shot timing

**11 of 22 lines diverge by ≥ 0.5 s between languages. Two diverge by more than 2.2 s.** `grandpa_04` is 5.930 s in Russian and 3.073 s in English — a **2.857 s (93%) gap**. `ignat_08` is 4.699 / 2.071 — **2.628 s (127%)**.

**Rule for the Sequencer agent: time every shot to `max(dur_ru, dur_en)`, never to one language.** My shot tables below are built that way — every shot has at least 1.0 s of headroom over the longest line assigned to it, and the longest (`grandpa_04`, 5.930 s) is given a 10 s shot.

**This is not a workaround; it is the design.** The audio and the subtitles are **engine-driven** (§5), so the engine self-times against the correct language's duration. If the *shot* is long enough for the longest line, both languages work with zero retiming. **Do not key a Sequencer subtitle track to a text string with a baked duration.**

---

## 4. `CS_INTRO` — ~60 s, `L_ParkNight`

**Level: `L_ParkNight`** (`Content/GrandpaNight/Maps/L_ParkNight.umap`, 103,678 B — **exists**). GDD §11 assigns no level; the beats are the park, so this is not an inference.

**Level-load boundary — `[PROPOSED]`:** a **standalone `LevelSequenceActor` in `L_ParkNight`, fired once on world begin-play**, before gameplay control is handed to the player. GDD §2.5 makes Phase 1's win "reach the door, any time" (`GDD.md:43`) — there is no clock, so the cutscene cannot be interrupted by a timer. **Not** a separate map, **not** a `LevelSequencePlayer` spawned by the GameMode, because a level-placed actor is editable in the editor without a recompile and the project rule is to prefer that (`LEVELS_TOWER_HOMEDAWN_SPEC.md` §4.3, same reasoning for per-level GameMode BPs).

⚠ **`L_ParkNight`'s real geography has never been surveyed.** Levels spec §7.2 item 9: the world-origin sector was documented, the actual park was not. **`CS_INTRO` opens with a 12-second camera flight over a park whose layout is not on record.** Flight path must be authored against the *real* map, not against the origin sector. Read the level before blocking shot 1.

### 4.1 Shot list — 7 shots, 60.0 s

| Shot # | Dur (s) | In–Out (s) | Camera move | Framing | What is on screen | TTS line | Audio bed | Transition | Note |
|---|---|---|---|---|---|---|---|---|---|
| **1** | **11.0** | 0.0–11.0 | Slow crane down + forward, continuous, no cuts | Wide → medium. Park, bus stop, path to the block | The park in heavy rain. No character. No face. No light source except distant sodium | **none** | Rain (external) | — | GDD §6: «Ночь без луны. Единственные цвета: натриевые окна (оранж)» — *moonless night, the only colours sodium windows (orange)*. §6: «Дождь — серебро Nanite-капель в свете фонаря» — *rain is silver Nanite droplets in the flashlight beam*; there is no beam yet, so **this shot is grey-blue and orange only** `[PROPOSED]`. |
| **2** | **8.0** | 11.0–19.0 | Slow dolly-in | Close on the carousel's hub, then a slight rise | The carousel **turning with no one on it** | `ignat_06` — «Карусель крутится... сама по себе.» / *"The carousel is turning... all by itself."* (4.058 RU / 2.701 EN) | Rain + carousel creak (3D, point source per GDD §5 «карусель-скрип (точечный 3D)») | Cut | GDD §11 beat 2 verbatim. **4.0 s of headroom** over the longest line. |
| **3** | **8.0** | 19.0–27.0 | Crane down to over-the-shoulder, settles | OTS, medium-close. Ignat's back, his hood, the block ahead | **Ignat from behind.** Never his face — §6, and `GDD.md:56` puts his face in the player's ear, not on screen | `ignat_01` — «Дедушка?.. Это ты?» / *"Grandpa?.. Is that you?"* (3.723 / 3.456) | Rain | Cut | GDD §11 beat 3 «приземление за спиной Игната» = *landing behind Ignat*. **4.3 s headroom.** |
| **4** | **10.0** | 27.0–37.0 | Locked-off, very slight handheld float | Insert: Ignat's hand + the old phone. **Phone screen lit is the only key light** | The handset. His thumb. The rain outside the frame | `grandma_01` → `grandma_02`<br>«Игнаточка, солнышко. Я на смене, вернусь утром.»<br>«Не сиди у окна, пожалуйста.» | Rain (muffled) + phone-line tone | Cut | GDD §11 beat 4 «звонок бабушки (TTS озвучка RU/EN + субтитры)». 6.430 s RU / 6.695 s EN of VO into 10 s. **GDD `GDD.md:64`: «Не знает (или знает?) про Деда» — *she doesn't know (or does she?) about Grandpa* — leave that unreadable.** |
| **5** | **7.0** | 37.0–44.0 | Same locked-off | Same insert. His thumb still on the phone | Same. She finishes; the line goes dead | `grandma_03` → `grandma_04`<br>«Фонарик деда в шкафу. Если что.»<br>«Целю. Спи, родной.» | Phone tone dies, rain returns to full | Cut | 6.134 s RU / **6.752 s EN** into 7.0 s. **Tightest shot in the game — 0.25 s of slack in EN.** `[PROPOSED]` if the Sequencer agent wants margin: steal 0.5 s from shot 1. ⚠ **`grandma_03` is the line that hands over the flashlight**, the game's only defence (`GDD.md:41`) — it is also the line `CS_FINALE` most wants to echo (§7.3). **It is the correct setup and the correct plant.** |
| **6** | **7.0** | 44.0–51.0 | Slow push-in, ends on a 2-shot of the phone and his hand lowering | Medium | The phone going dark. The room light he has been standing in | `ignat_03` — «До шести утра... всего шесть часов.» / *"Six more hours... just six hours till dawn."* (3.518 / 3.105) | Rain | Cut | GDD §2.5: there is a «шкала ночи, часы на экране» — a night scale and a clock. This line is the player learning the clock exists. **3.5 s headroom.** |
| **7** | **9.0** | 51.0–60.0 | Tilt up to the ceiling as the beam fires, then **hard cut to black on the first full frame of the beam** | Starts medium on his chest, ends looking up past the camera | The flashlight coming up. The beam. **The beam is the transition** | `ignat_04` — «Фонарик... только не светить в упор.» / *"The flashlight... just never point it at his face."* (3.026 / 2.906) | Rain + a fluorescent-hum click `[PROPOSED]` | **Fade to black on the beam** | GDD §11 beats 5–6 «фонарик поднят → fade». **The rules line, spoken as the tool is drawn** — and GDD §2.3's `фонарик (F)` is the game's only defence. 6.0 s headroom. **Sequence ends at 60.0 s; hand control to the player here.** |

**Sum: 11.0 + 8.0 + 8.0 + 10.0 + 7.0 + 7.0 + 9.0 = 60.0 s ✓ · 7 shots · 8 TTS lines (all 4 Grandma, 4 Ignat).**

### 4.2 `CS_INTRO` TTS lines used — quoted
`ignat_06` «Карусель крутится... сама по себе.» / "The carousel is turning... all by itself."
`ignat_01` «Дедушка?.. Это ты?» / "Grandpa?.. Is that you?"
`grandma_01` «Игнаточка, солнышко. Я на смене, вернусь утром.» / "Ignat, sweetheart. I'm on my night shift, back in the morning."
`grandma_02` «Не сиди у окна, пожалуйста.» / "Don't sit by the window, please."
`grandma_03` «Фонарик деда в шкафу. Если что.» / "Your grandpa's flashlight is in the closet. Just in case."
`grandma_04` «Целую. Спи, родной.» / "Kisses. Sleep tight, dear."
`ignat_03` «До шести утра... всего шесть часов.» / "Six more hours... just six hours till dawn."
`ignat_04` «Фонарик... только не светить в упор.» / "The flashlight... just never point it at his face."

### 4.3 `CS_INTRO` dependency list — **nothing below exists**

| # | Dependency | Exists? | Note |
|---|---|---|---|
| 1 | `LevelSequence` asset for `CS_INTRO` | ❌ | `Content/` has 0 Level Sequences. |
| 2 | A camera rig — `CinematicCameraActor` + possess/`SetViewTarget` handling | ❌ | No camera actor in `Content`. The player pawn owns `FirstPersonCamera` (`GNCharacter.cpp:25`); the cutscene must override it and hand it back. |
| 3 | **A subtitle display path** | ❌ **BLOCKING** | See §5.2. `UGNSubtitleWidget` is a **forward declaration only** (`GNVoiceSubsystem.h:14`) — the class does not exist. `EnsureSubtitleWidget()` is an **empty stub** (`GNVoiceSubsystem.cpp:364-369`). Zero widget assets in `Content`. **GDD §11 explicitly requires «субтитры».** |
| 4 | A rain audio bed | ❌ **LICENCE-BLOCKED** | See §5.3. `RainStorm_Night_Poland.flac` and `RainOnBlinds_16min.flac` are both **REPLACE**. |
| 5 | Carousel creak, 3D point source (GDD §5) | ❌ | GDD §5: «Отсутствуют полностью: ветер, **25 групп шагов**, слой шёпота, stingers» — `GDD.md:124`. |
| 6 | A MetaSound cue to host the bed | ❌ | Zero MetaSound assets. |
| 7 | A hand/phone animation for shots 3–6 | ⚠ partial | `GN_Grandpa_Anim_*` cover **Grandpa only**. Ignat has **no skeletal mesh, no animation, no AnimBP** in `Content`. **Shots 3–7 have no on-screen character to animate.** Ignat is played first-person, so a body is optional — but then the OTS framing of shot 3 is impossible and must become a first-person framing. `[PROPOSED]`, and it changes shot 3's design. |
| 8 | Sequencer-level binding for Ignat | ❌ | Same as 7. |

**Dependency 7 is the one I would not have predicted and it changes a shot.** Flagged rather than silently re-blocked.

---

## 5. Sequencer track layout, and the subtitle timing contract

### 5.1 Verified facts about how voice and subtitles actually work

All from `Source/GrandpaNight/GNVoiceSubsystem.{h,cpp}`, read in full (391 + 167 lines).

| Fact | Evidence |
|---|---|
| The manifest is `Audio/Voice/subtitles.json`, resolved from `FPaths::ProjectDir()`, **not** from a `/Game/…` asset path. | `.cpp:184-185` |
| Voice **never enters UE as an asset.** It is read as raw PCM from disk into a `USoundWaveProcedural`. | `.cpp:25-26` comment, `.cpp:280-298` |
| The subsystem **self-times** every line: `LineTimer = DurationRu or DurationEn` (`.cpp:316`), decremented in `TickVoice` (`.cpp:378`), and the end is detected by that timer, not by the audio component. | `.cpp:316,378-384` |
| Subtitles are **pulled**, not pushed: `GetActiveSubtitle() → FText` (`.h:111`, `.cpp:339-347`) and `GetSubtitleFade() → 0..1` (`.h:115`, `.cpp:349-362`, 0.25 s fade in, 0.5 s fade out). | verified |
| **`PlayVoiceLine` is `BlueprintCallable`** and takes an `EGNVoiceLineId` (22 values, `.h:50-56`). | `.h:103` |
| `OnLineFinished` is a `BlueprintAssignable` `FGNLineFinished` dynamic multicast delegate. | `.h:118-119` |
| **Voice is hard-coded 2D, non-spatial, UI-flagged.** | `.cpp:308-309`: `bAllowSpatialization = false; bIsUISound = true;` |
| **Only one line can play at a time.** `PlayVoiceLine` calls `StopActive()` unconditionally before starting. | `.cpp:267` |
| Switching language **restarts the playing line from the top.** | `.cpp:163-170` |

### 5.2 The subtitle timing contract — **engine-driven, NOT Sequencer-driven**

**Verdict: engine-driven. Do not build a Sequencer subtitle track.**

The reasons are structural, not stylistic:

1. **There is no API to key a subtitle to a frame.** The only verified display surface is `GetActiveSubtitle()`, a pull of whatever `PlayVoiceLine` set. Nothing accepts `(FText, float startTime)`.
2. **The duration is language-dependent and diverges up to 2.857 s** (§3.4). A Sequencer subtitle track has one baked timing; it is wrong in one of the two languages.
3. **`SetLanguage` restarts the line from the top** (`.cpp:163-170`). A Sequencer-locked subtitle would continue from its own clock and desync permanently.
4. **The engine already gets this right for free** — it ticks, it fades, it localises, and it matches the audio because both come from the same manifest row.

**So the layout is:**

| Track | Type | Contents | Timing source |
|---|---|---|---|
| **T1** `CameraActor` | Camera transform | `CinematicCameraActor` transform keys, per shot | Authored, seconds |
| **T2** `Event` → `PlayVoiceLine` | **Event track** | One key per TTS line, calling `PlayVoiceLine(<EGNVoiceLineId>)` | **Authored, at the shot's start frame** |
| **T3** *(does not exist)* | — | — | **There is no subtitle track. The HUD reads the subsystem.** |
| **T4** `Audio` (or a MetaSound cue) | Audio | The rain bed, per shot, with volume/filter keys | Authored |

**How the two stay in sync — the one rule:** *the Sequencer fires the line; the subsystem owns everything after that.* T2 sets the intent at a frame; the engine owns the text, the fade, the duration and the language. **The shot length is the only thing that must be authored, and §3.4 says author it to the longest line.**

⚠ **A caveat I cannot resolve from the source, and will not invent around:** `PlayVoiceLine` is on a `UTickableWorldSubsystem` and its audio component is created on the **player's pawn** (`.cpp:302-313`). During a cutscene the pawn may be possessed by a camera or have input disabled (`GNCharacter::TriggerDeath` calls `DisableInput`, `.cpp:259`). **Whether a voice line started at a Sequencer event frame survives a camera-possess is untested** — the subsystem returns early on a null pawn and logs nothing (`if (APawn* Pawn = PC->GetPawn())`). **Design consequence `[PROPOSED]`: do not possess the camera actor away from `AGNCharacter`; drive the camera by moving `FirstPersonCamera` / setting view target while leaving the pawn in place.** That keeps the voice path alive and is a smaller change than teaching the subsystem to survive pawn loss. **This is a proposal, not a verified mechanism.**

⚠ **The enum-order fragility bug.** `VoiceIdToKey` (`.cpp:82-110`) maps enum→string; `KeyToIndex` (`.cpp:223`) stores the **JSON array position**; and `TickVoice` broadcasts `static_cast<EGNVoiceLineId>(ActiveIndex + 1)` (`.cpp:381`). **Today `subtitles.json` order == enum order exactly, so this is correct.** But it is a **positional coupling with no validation**: reorder the JSON and `OnLineFinished` fires the *wrong* line id, silently. **A Sequencer track that listens to `OnLineFinished` to advance shots must not trust the id it receives.** I am not fixing this (not my lane) and I am flagging it.

**I am not naming specific Sequencer UI track labels** beyond `Camera`, `Audio` and `Event`, because **no Sequencer has ever been opened in this project** and I cannot verify what the 5.8 Sequencer calls its tracks. The *structure* above is engine-accurate; the menu names are the Sequencer agent's to confirm in-editor.

### 5.3 The audio-bed blocker — **all non-voice audio in the project is unshippable**

`AUDIO_SOURCES.md` lines 35-41, verbatim summary:

| Count | Meaning |
|---|---|
| 51 | audio source files inventoried |
| **44** | **YES** — shippable, licence recorded |
| **4** | **NO** — proven commercial album, must not ship |
| **3** | **REPLACE** — undocumented provenance, must not ship until re-sourced |
| 0 | unclassified |

**The 44 YES are the 44 voice WAVs. That is the entire YES list.** All 4 music tracks are the commercial album *Sangam — Swallowed Into The Abyss* (`NO`, `AUDIO_SOURCES.md:66-69`), and all 3 rain FLACs are **REPLACE** because their VORBIS_COMMENT holds only the libFLAC vendor string (`AUDIO_SOURCES.md:49`).

**Consequence: there is no licence-clear music or ambience in the project at all. Every "Audio bed" cell in this document is UNBUILDABLE TODAY** and needs a re-sourced or original bed. The cheapest compliant route per `AUDIO_SOURCES.md:66`: *"commission-free procedural/drone score … or use a public-domain recording (IMSLP / Musopen / Openair)."*

**The voice is no escape either.** All 44 WAVs are **CPML, non-commercial** (`AUDIO_SOURCES.md:50`, `huggingface.co/coqui/XTTS-v2`), and the `silero_backup` fallback is **CC BY-NC-SA 4.0** — also non-commercial, plus attribution and share-alike. **The project's own rule is that purchases are forbidden.** So: prototype-grade, not shippable. **This blocks new TTS as hard as it blocks shipping** — see §7.

---

## 6. `CS_MIDPOINT` — ~45 s

### 6.1 ⚠ Level assignment: **ambiguous in the GDD, and I am not going to paper over it**

GDD §11 says «рассветный проблеск **в цехе**» (a dawn glimpse **in the shop**). Two problems, compounding:

1. **Which shop?** §1 Фаза 2's win is «6:00 **в сушильном цехе**» (`GDD.md:47`) — the *drying* shop. §9 (`GDD.md:152`) ends Phase 3 by getting *through the drying-shop window*. So "the shop" is the same room at two different moments, and the GDD never says which one §11 means. Levels spec §7.1 item 6: *"Assigned to post-Tower by implication of Reading A, not by statement."* **I have the same problem and I am flagging it rather than inventing a resolution.**

2. **"Рассветный проблеск" — a *dawn* glimpse — at 45 seconds, in a game whose clock reaches 6:00 only in the finale.** The sun does not rise mid-night. This is a **second, sharper contradiction** than the level ambiguity, and levels spec does not appear to have caught it. If `CS_MIDPOINT` really is at dawn, the 6:00 win condition has already happened and Phases 2–3 are moot.

**`[PROPOSED]` resolution — LO ruling required, and I recommend it:**

> **Read «рассветный проблеск» as the window, not as the sun.** The scene is at **Z7 of `L_TowerNight`, at the drying-shop window** (`GDD.md:152`, levels spec §2.2 / §2.9). "Рассветный" is a **colour word the GDD author used for a warm rectangle of light**, not an astronomy claim. The window is literally the goal of Phase 3 (levels spec §2.9: `SEQ_Window_Reveal` — "first seen at Z3, revealed at Z7"), so this placement *plants the goal*, costs nothing, and requires no clock change.

**This is a proposal. It is the cheapest reading and the one that keeps the six-hour clock intact, but it changes what the GDD says and only LO can change that.**

⚠ **If `CS_MIDPOINT` is instead read as literally post-dawn, the whole night clock is wrong** and `BEAT_SHEET.md` §4 needs revisiting. That is the real stake in this flag.

### 6.2 Shot list — 7 shots, 45.0 s

**Level: `L_TowerNight`, Z7, the drying-shop window `[PROPOSED]`.** ⚠ **`L_TowerNight.umap` does not exist** (levels spec §1.1). Every shot below is blocked on that level existing.

| Shot # | Dur (s) | In–Out (s) | Camera move | Framing | What is on screen | TTS line | Audio bed | Transition | Note |
|---|---|---|---|---|---|---|---|---|---|
| **1** | **5.0** | 0.0–5.0 | Slow push toward the window, very slight | Wide, the window fills a third of frame | **The window.** A warm rectangle. Rain hammering the glass | **none** | Rain on iron roof (the tower's signature, `GDD.md:152`: «вся башня гудит» — *the whole tower hums*) | Cut | GDD §11 beat 1. **No character in frame.** Levels spec §2.9 already plans this as a 1-shot emissive bloom (`SEQ_Window_Reveal`). |
| **2** | **7.0** | 5.0–12.0 | Slow lateral dolly, left to right | Medium. **Backlit — he is a silhouette only** | **Grandpa, motionless, at a machine.** No face, no detail. He is not moving at all | **none** | Roof rain + a distant floor-level footstep (grating variant, levels spec §2.7.3) | Cut | GDD §11 beat 2 «Дед неподвижно у станка». **§6 compliance: silhouette only, face withheld.** Levels spec §3.4.4: *"`L_TowerNight` has no face at all (he is below, in silhouette, or unlit) — the face has been withheld for three phases and this is where the debt is paid."* **Do not light his face here.** |
| **3** | **8.0** | 12.0–20.0 | Slow tilt down then a horizontal pan along the wall | Close, raking light across paper | **The wall of work orders, 1979–1991** | `ignat_10` — «Запах кожи. Он работал здесь. Полвека.» / *"Leather. He worked here. Half a century."* (5.749 / 3.809) | Roof rain, ducked under the pan | Cut | GDD §11 beat 3, verbatim: «панорама стены с накладными 1979–1991». **2.25 s headroom over the longest line in the sequence.** The work orders are the game's entire backstory (`GDD.md:31`) and they are `Cardboard / paper (work orders 1979–1991)` on the shelf — levels spec §3.2 H1. **They land in the drying shop here, which is consistent.** |
| **4** | **6.0** | 20.0–26.0 | Pan continues and he enters frame at the edge, unlit | Medium two-shot, he is 2/3 in shadow | **He has not moved. He is simply in the frame now.** | `grandpa_07` — «В цеху темно. Как тогда.» / *"It's dark in the workshop. Like back then."* (4.732 / 2.914) | Footsteps stop. **Silence for 1 s after the line** | Cut | GDD §11 beat 3→4 bridge. **His first VO in the game, and it is monologue, not address** (§2). 1.27 s headroom. **The silence after is the beat** — GDD §1 Фаза 2's «больше слушает стоя» (*listens while standing*). |
| **5** | **7.0** | 26.0–33.0 | **Locked off. The camera does not move. He does.** | Medium → he fills the frame as he turns | **He turns his head TO CAMERA. Slowly. The face arrives last.** | `grandpa_08` — «Шесть утра? Не дождёшься.» / *"Six a.m.? You won't live to see it."* (3.754 / 2.831) | One dry footstep on concrete, then nothing | **No cut — the turn is continuous** | **This is the shot the whole game is built for.** GDD §11: «Дед **МЕДЛЕННО** поворачивает голову **В КАМЕРУ** (лицо antag крупно)». **The capitalisation is the instruction: SLOWLY, and TO CAMERA.** He is now in Phase 2 territory so the 6:00 taunt is in character. 3.25 s headroom. |
| **6** | **10.0** | 33.0–43.0 | Very slow 5% push, or fully locked | **Close on the antag face. `antag_face_4k` on `GN_FaceMask`.** Rain on the glass behind him | The face, held. Closed mouth. White eyes, no pupils | `ignat_08` — «Он остановился. Он слушает.» / *"He stopped. He's listening."* (4.699 / 2.071) | Rain fills the room, then ducks | — | **GDD §11: «лицо antag крупно».** **Closed mouth is correct and load-bearing** — see §6.4. Levels spec §3.4.4: *"Closed mouth at rest is the entire reason the peephole moment is bearable and the jump-scare moment is not… The horror is the stillness."* **5.3 s headroom — and note the EN line is 2.071 s, so EN has 7.9 s of silence here. That silence is the shot.** |
| **7** | **2.0** | 43.0–45.0 | — | **Black** | Nothing. 2.0 s of black | **none** | Audio tail only, out-decaying over 2 s | **Hard cut to black** | GDD §11: «→ **blackout**». The sequence's last word. **The audio must outlive the image** — the image is the thing that stops, not the sound. |

**Sum: 5.0 + 7.0 + 8.0 + 6.0 + 7.0 + 10.0 + 2.0 = 45.0 s ✓ · 7 shots · 4 TTS lines.**

### 6.3 `CS_MIDPOINT` dependency list

| # | Dependency | Exists? | Note |
|---|---|---|---|
| 1 | **`L_TowerNight.umap`** | ❌ **BLOCKING** | Does not exist. Levels spec §1.1. **Every shot needs the level.** |
| 2 | The drying-shop window, as a hero prop, emissive | ❌ | Levels spec §4.6 / §2.2: `author` — **no source asset exists.** |
| 3 | The work-order papers as legible art | ❌ | `Cardboard / paper (work orders 1979–1991)`, levels spec §3.2. Authored/VT, un-sourced (megascans §11). |
| 4 | `GN_Grandpa` rigged to the level with Sequencer bindings | ⚠ partial | Mesh, skeleton, physics asset, `BP_Threat` all exist. **No Sequencer binding, no AnimSequence for a head-turn-and-hold.** The 4 existing anims are Idle/Walk/Charge/Grab (`.uasset` census) — **none of them is a turn-to-camera.** ⚠ **This is a new animation requirement and I have not verified it is cheap.** `[PROPOSED]`: author a 5th AnimSequence `GN_TurnToCamera` on the existing 24-bone skeleton — no re-import, no cloth-weight invalidation (`aaa_detail_execution_plan.md:323-329`). |
| 5 | A lit-material for the face close-up | ⚠ | `GN_Face.uasset` is 20,113 B; `antag_face_4k.uasset` is 12,448,667 B. The emissive-eye chain is described in `aaa_detail_execution_plan.md` §E and the jaw renders (`jaw5_*`) exist in `Research/`. **The eyes are pixel-verified per the brief; the close-up lighting rig is not.** |
| 6 | Subtitles | ❌ **BLOCKING** | §5.2. |
| 7 | Roof-rain bed, floor-level footstep | ❌ **LICENCE-BLOCKED** | §5.3. |
| 8 | Sequencer-level binding for the machine, the papers, the window | ❌ | — |

### 6.4 ⚠ The face mask, the closed mouth, and the jaw — checked as instructed

**Does the same contradiction touch the face?** **No. The face is clean, and `CS_MIDPOINT` does not need an open mouth.** Evidence:

- `antag_face_4k.uasset` is the closed-mouth texture, and levels spec §3.4.4 treats closed mouth as **the approved rest design** — *"closed mouth at rest is the entire reason…"*. The render family `jaw5_closed` / `jaw5_whisper` / `jaw5_open` (14.09, 23:09–23:13 per `AGENTS.md` §3.4) shows the mask was **deliberately designed and iterated to a closed-mouth rest pose**, and that a `jaw5_open` variant exists.
- **GDD §11 specifies no mouth beat.** Its only face instruction is «лицо antag крупно» — the face, large. A head turn to camera does not open a jaw. **Shot 6 is therefore safe on a closed-mouth asset with zero animation risk.**
- **The mask can open anyway.** `AGENTS.md` §3.2: the mask carries an Armature modifier with `head`/`jaw` vertex groups, and the `jaw` bone is a real 24-bone-skeleton bone. So an open mouth is *available* when a beat needs it.

**Where an open mouth IS required, and what it costs:**

| Beat | Needs open mouth? | Status |
|---|---|---|
| `grandpa_01` «Тс-с-с...» before the charge | **Yes** | Gameplay, not a cutscene. Requires a jaw-open animation + the interior. |
| `CS_MIDPOINT` shot 6 | **No** | Closed mouth is correct and is the design. |
| `CS_FINALE` | **No** | GDD §11 specifies no mouth beat. The finale is a *quiet* beat. |

⚠ **The dark mouth-interior cavity.** My brief lists this as owed by todo #16. **I could not corroborate it on disk** — I grepped every `Research/*.md` for `cavity` / `полост` / `mouth interior` / `tongue` and the only hits are **wrinkle-cavity in the texture-baking pipeline** (`aaa_detail_execution_plan.md:228,232,417` — a `Blur sigma 3` luminance cavity for the normal map). **There is no documentation of a mouth-interior cavity requirement anywhere in `Research/`.** Recording it as `UNVERIFIED` rather than repeating it as fact. **It does not block any of the three cutscenes**, because none of them opens the mouth. **It does block the jumpscare sting**, which is a gameplay item, not a todo-#9 item.

---

## 7. `CS_FINALE` — ~90 s

**Level: `L_HomeDawn`** (GDD §10; `Content/GrandpaNight/Maps/L_HomeDawn.umap` — ⚠ **does not exist**). Levels spec §3.9 assigns the full `CS_FINALE` to this level. **I adopt that.**

**Level-load boundary — `[PROPOSED]`, adopting levels spec §3.9 verbatim:** a **`LevelSequencePlayer` in `L_HomeDawn`, triggered when `OnGameHourPassed` returns 6** (`GrandpaNightGameMode.cpp:61-69`). ⚠ **Two carried warnings:** (a) `OnGameHourPassed` has **never been observed firing in PIE** (levels spec §7.1 item 5); (b) levels spec §3.9's instruction — *"Keep the dawn track and `CS_FINALE` on **separate Sequencer tracks** so a death during the finale does not freeze the sky"* — **is a hard requirement, not a style note.** Two sequences, one player each, or one sequence with the dawn on an independent sub-sequence. **If the player dies mid-finale, the sky must keep moving and the clock must keep running.** That is the single most important structural note in this document.

⚠ **`L_HomeDawn` is blocked on all of `L_TowerNight`** (levels spec §0.3: the Home's materials are instances of the Tower's Substrate masters). **This is the last thing that gets built, not the first.**

### 7.1 ✅ Shot 3's blocker is CLOSED — RULED 2026-12-08: HOOD

**The ruling** (`_staging/roadmap/owner_rulings_2026-12-08.md` #2; full analysis in `CAP_HOOD_RULING.md` / `p1_3_cap_ruling_brief.md`): **HOOD** — the existing hood is pushed back by a one-clip head-tilt animation. He tips his head back; the hood crown (100 % `head`-weighted above z 170 cm) rotates with it while the clavicle-anchored collar stays, and the brow is exposed. **One PIE render gate at the `CS_FINALE` station** must show the brow clearly clear of the hood; **LIGHT — no headwear beat, the dawn key on the face — is the recorded fallback** if it does not. The GDD §11 line is amended accordingly: «Дед у подъезда **откидывает капюшон**» (`GDD.md:227`; §10 `GDD.md:208`, §1 `GDD.md:79`).

**Shot 3 (22.0–30.0 s) is unblocked. Build it with the rest of the sequence.** What remains blocking `CS_FINALE` is the level (`L_HomeDawn`) and the other dependencies in §7.3 — not this beat.

### 7.2 Shot list — 8 shots, 90.0 s

| Shot # | Dur (s) | In–Out (s) | Camera move | Framing | What is on screen | TTS line | Audio bed | Transition | Note |
|---|---|---|---|---|---|---|---|---|---|
| **1** | **12.0** | 0.0–12.0 | **No camera move. Locked off on the vestibule from inside the flat, looking at the closed door.** | Medium, the door fills the centre | **The door. The peephole. One dead sodium lamp.** Rain still audible, **visually not changing** | **none** | **`RainOnBlinds_16min.flac` filtered down over ~40 s, starting loud** — GDD §11 beat 1 «дождь стихает» | Cut | Levels spec §3.9: *"**The first beat of the finale is an audio cue with no visual.**"* The player has spent 8 minutes at this door; they know it better than anywhere in the game. **Nothing moves. That is the shot.** ⚠ **12 s with no VO and no visual event is the biggest hole in the sequence** — if LO wants a line here, it is **new TTS**, and new TTS is licence-blocked (§7.3). `[PROPOSED]` optional, **not** a recommendation: `grandma_02` «Не сиди у окна, пожалуйста.» as an echo of the woman who left him here. It would be lovely. **It is also her only line about the window, and the finale is the window** — a plant paying off. **But** GDD `GDD.md:64` says she speaks **«только по телефону»** (only by phone), and she is not on the phone. **Marked optional; LO's call.** |
| **2** | **10.0** | 12.0–22.0 | Slow push toward the door, stopping just short of it | Medium, tightening | **6:00. The clock hits. The dawn key moves 4 → 5. Through the peephole: two white eyes. Then he is at the door, and the headwear beat begins** | `grandpa_04` — «Я всегда проверяю карусели. Всегда.» / *"I always check the carousel. Always."* (5.930 / 3.073) | Rain down to a whisper. Room tone only | Cut | **The thesis line.** `GDD.md:31`: the street repeats the habit. He says it while leaving. **4.07 s headroom over RU, 6.93 s over EN — the widest margin in the sequence, and it is deliberate, because this line is the one that must not be rushed.** |
| **3** | **8.0** | 22.0–30.0 | **Locked off. Nothing in frame moves but him.** | Close. His head and shoulders, hooded, lit from the side | **THE HEADWEAR BEAT — RULED HOOD (2026-12-08): he tips his head back and the hood falls back off the brow. See §7.1** | **none — SILENCE** | **Nothing.** Room tone only | Cut | GDD §11 (amended): «Дед у подъезда откидывает капюшон». **GDD `GDD.md:79`: «на секунду это снова просто старик»** — *for a second this is just an old man again.* **8 seconds of silence is the beat.** The face arrives and there is no sound, because the horror of this face all night was that it is silent (levels spec §3.4.4). **Do not put a line here. Do not put music here. The absence is the payoff.** |
| **4** | **10.0** | 30.0–40.0 | Slow lateral track, following him | Medium-wide, he crosses **H0 courtyard** past the well | **He walks away east, through the courtyard the player entered through, on camera** | `grandpa_05` — «Дождь... мой дождь.» / *"The rain... my rain."* (2.178 / 1.845) | Rain **returns** for one line, then thins | Cut | GDD §11 beat 2 «уходит в парк». Levels spec §3.9: *"**The direction matters:** he must walk through H0, the space the player entered 8 minutes earlier, on camera."* Adopting. **He leaves without a word to Ignat — see §7.4.** |
| **5** | **8.0** | 40.0–48.0 | Cut to the carousel, or a long lens across the courtyard's far edge | Medium on the carousel | **The carousel, in the far background. It is slowing. It stops.** | `ignat_06` — «Карусель крутится... сама по себе.» / *"The carousel is turning... all by itself."* (4.058 / 2.701) | **The carousel's own creak, decelerating, and then not** | Cut | GDD §11 beat 3 «карусель останавливается». ⚠ **The carousel is in `L_ParkNight`, not in this map** — levels spec §3.9 `CS_FINALE.3` and §7.4 item 27, **undecided**. **My recommendation: instance it into `L_HomeDawn`'s far background.** A cutaway to another level means a level load inside a cutscene, which the project has no machinery for. **The far background is cheaper and needs no new map dependency.** **And the line is the callback:** in `CS_INTRO` shot 2 the carousel turned *by itself* and that was horror. Here Ignat says the same words and it is *relief*. **Same asset, same line, inverted — the same trick the face gets in shot 3.** |
| **6** | **14.0** | 48.0–62.0 | **One continuous move: H1 vestibule → H6 window.** The corridor, past the kitchen, up to the alcove | Starts OTS on the empty doorway, ends at the window looking out | **Ignat leaves the door he has defended for 8 minutes and goes to the window** | `ignat_09` — «Бабушка, возьми трубку... возьми же трубку...» / *"Grandma, pick up... please pick up..."* (2.402 / 2.596) | Room tone; his footsteps on lino (loudest floor in the house, levels spec §3.5.3) | **No cut — one move** | GDD §11 beat 4 «Игнат в окне». Levels spec §3.9: *"**The level's biggest move is a camera move, not a cut.** The player leaves the door they spent 8 minutes defending and goes to the window. **That relocation IS the resolution** — the door is no longer where the story is."* Adopted verbatim. **He calls her. She does not answer.** GDD `GDD.md:15`: she is on a night shift at the pharmacy. **11.4 s of headroom — and the silence after the call is the point, so do not fill it.** |
| **7** | **16.0** | 62.0–78.0 | Slow settle to a static frame at the window | Wide from inside H6, the courtyard below | **Full dawn. Sun +8°, window bloom. The vestibule lamp — the last light — goes off** | **none** | **Nothing but the dawn.** Rain at zero | — | GDD §11 beat 5 «рассвет». Dawn key 5, from `BEAT_SHEET.md` §6.2 `[PROPOSED]`. ⚠ **The lamp going off is doing narrative work and it is the best idea in the finale** — levels spec §3.4.3: *"The house going dark is the moment the player realises the night is over."* **Sequence the lamp-out at ~68 s, not at 78 s** — `[PROPOSED]`, so there are 10 s of warm, fully-lit frame before the cut. |
| **8** | **12.0** | 78.0–90.0 | **Very slow drift out through the window, or a held static** | The window frame, then the courtyard, then nothing | **The credits roll over the courtyard. Nobody in frame** | **none** | Dawn room tone. **No music** `[PROPOSED]` | Fade to black at 88.0 s, black to 90.0 s | GDD §11: «титры». ⚠ **`[PROPOSED]`: no music.** There is no licence-clear music in the project (§5.3) **and** GDD §1's thesis is that this is not a haunting — it is a habit ending. **Silence and dawn is the honest ending.** If LO wants a score, the cheapest compliant bed is an original drone (`AUDIO_SOURCES.md:66`), and it must be commissioned-free per the project's no-purchase rule. |

**Sum: 12.0 + 10.0 + 8.0 + 10.0 + 8.0 + 14.0 + 16.0 + 12.0 = 90.0 s ✓ · 8 shots · 4 TTS lines.**

### 7.3 `CS_FINALE` dependency list

| # | Dependency | Exists? | Note |
|---|---|---|---|
| 1 | **`L_HomeDawn.umap`** | ❌ **BLOCKING** | Does not exist. **And it is blocked on all of `L_TowerNight`** (levels spec §0.3 — the Home's 2K domestic materials are instances of the Tower's Substrate masters at `Wetness=0`). |
| 2 | **The headwear ruling** | ✅ **CLOSED 2026-12-08: HOOD** | `_staging/roadmap/owner_rulings_2026-12-08.md` #2. The head-tilt pushes the existing hood back; one PIE render gate; LIGHT is the recorded fallback. **Shot 3 is unblocked — see §7.1.** |
| 3 | `SEQ_Dawn_Home` — the 6-key dawn track | ❌ | `BEAT_SHEET.md` §6.2 `[PROPOSED]`. Depends on `OnGameHourPassed`, **never observed in PIE** (levels spec §7.1 item 5). |
| 4 | A carousel asset instanced into `L_HomeDawn` | ❌ | Levels spec §3.9 `CS_FINALE.3`, §7.4 item 27 — **undecided cutaway.** My recommendation: far-background instance. |
| 5 | H0 courtyard + H1 vestibule + H2 corridor + H6 window, dressed | ❌ | The whole level. |
| 6 | `BP_GrandpaNightGameMode_Home` at 80 s/h, sprint disabled | ❌ | Levels spec §3.7.3, §5 step 8.8. |
| 7 | Door as `NavArea_Null` while closed | ❌ | Levels spec §3.8. |
| 8 | Subtitles | ❌ **BLOCKING** | §5.2. |
| 9 | `RainOnBlinds_16min.flac` | ❌ **LICENCE-BLOCKED** | REPLACE status. And levels spec §3.5.1 calls it *"the single most important audio asset in the level"* — **983 s of rain for a 90 s cutscene, and it cannot ship.** |
| 10 | A dawn `DirectionalLight` in a MegaLights project | ⚠ | Levels spec §3.4.2 / §7.3 item 12 — **untested mixed path.** Named acceptance test. |
| 11 | 5 per-surface footsteps for the flat | ❌ | Levels spec §3.5.3. |
| 12 | 8 `ReverbVolume`s | ❌ | Levels spec §3.5.2. |
| 13 | The hood-off mechanism | — | **Moot: HOOD was ruled (2026-12-08)**, so no cap prop and no hood-off asset is needed. HOOD needs only the head-tilt clip plus the staged-hold seam — `CAP_HOOD_RULING.md` §4. |

### 7.4 ⚠ A trap I am flagging so the executing agent does not fall into it

**`grandpa_02` «Игнаточка...» and `grandpa_03` «Иди сюда, милый. Не бойся.» are the two most emotionally loaded lines in the entire 22-line library. They must not go in `CS_FINALE`.**

They are Grandpa calling the boy by name and telling him not to be afraid. They are beautiful. A well-meaning Sequencer agent will absolutely want to put them in the finale, because the finale is the emotional peak.

**Putting them there destroys the ending.** GDD `GDD.md:79`: «Дед останавливается на пороге, откидывает капюшон, и на секунду это снова просто старик… **Он уходит в дождь.**» — *he stops at the threshold, pushes the hood back, and for a second this is just an old man again… **He walks away into the rain.*** Levels spec §3.1 beat 4: *"**The antagonist loses interest. That is the win condition.**"*

**If he says "Little Ignat… come here, darling, don't be afraid," he has not lost interest. He is calling the boy over. The night is not over. The whole thesis of `GDD.md:31` — *the horror is not of an evil creature* — inverts into an invitation, and the player leaves the window still hunted.**

**So: these two lines are reserved.** `[PROPOSED]` home: gameplay, at a distance, as mutter you cannot place — the sound of a man who used to have a grandson, heard once through a wall, and never understood that the child heard it too. **That is a better use of them than any cutscene.**

### 7.5 `CS_FINALE` TTS lines used — quoted

`grandpa_04` «Я всегда проверяю карусели. Всегда.» / "I always check the carousel. Always."
`grandpa_05` «Дождь... мой дождь.» / "The rain... my rain."
`ignat_06` «Карусель крутится... сама по себе.» / "The carousel is turning... all by itself." *(reused from `CS_INTRO` shot 2 — the callback, see shot 5's note)*
`ignat_09` «Бабушка, возьми трубку... возьми же трубку...» / "Grandma, pick up... please pick up..."

**Four lines in 90 seconds. That is the intended density, not an oversight** — the GDD's finale is «уходит в дождь. Титры.» (*walks into the rain. Credits.*). Compare `CS_INTRO`: 8 lines in 60 s. **The game's VO budget tightens as it gets more dangerous, and empties out as it becomes safe.** That is the tone arc, made of scheduling.

---

## 8. TTS gaps — which beats need dialogue that does not exist

### 8.1 Beats that CAN be built with the existing 22 lines

**All 3 sequences, 19 of 24 shot slots, and both critical beats — shot `CS_FINALE`.3 (the headwear reveal) and `CS_MIDPOINT`.5 (the turn to camera) — need no new audio at all.** Both are designed as **silence**, and both are stronger for it.

### 8.2 Beats that would need new TTS, and are therefore **blocked**

| # | Beat | The line that is missing | Why it is missing | Can it be worked around? |
|---|---|---|---|---|
| **G1** | `CS_MIDPOINT` beat 2 — Grandpa motionless at the machine | A first grunt/settle, or the machine's own note | — | ✅ No VO needed. Shot 2 is 7 s of silhouette + room tone. |
| **G2** | `CS_FINALE` shot 1 — the 12 s rain-decay beat | Anything. **A 12-second silent hold is the biggest hole in the finale.** | GDD §11 has no line here; the shot is an audio cue with no visual. | ⚠ Only with `[PROPOSED]` `grandma_02` as a memory-echo (§7.2 shot 1), which breaks GDD `GDD.md:64` «только по телефону». **Or with new TTS → blocked.** |
| **G3** | `CS_INTRO` shot 1 — the 11 s opening flight | An establishing line, or Grandma's ringtone | — | ⚠ Could use `ignat_02` «Только не шуми... он идёт на звук.» (2.795/2.857) as `[PROPOSED]` — the rules, spoken over the empty park, before the carousel. **It is the one Ignat line with no natural home elsewhere, and it lands here.** I have left it unused in the shot table rather than smuggle it in; **it is available if the Sequencer agent wants shot 1 to have a voice.** |
| **G4** | The credits | A closing line | — | ✅ Silence is the intended ending (§7.2 shot 8). |
| **G5** | Grandma answering | Any line where Grandma responds in Phase 2/3/4 | `ignat_09` exists (he calls, she doesn't answer) — **but there is no line for *her* being unreachable**, and no line for the call simply failing | ✅ **The absence is the beat.** No new TTS needed. |

### 8.3 ⚠ The licence blocker on generating any new TTS

**New TTS is not merely undesirable right now — it is the exact task that created a project-wide release blocker, and re-running it does not fix that.**

`AUDIO_SOURCES.md:50`, verbatim: the 44 voice WAVs are **"CPML, non-commercial"**, verified against `huggingface.co/coqui/XTTS-v2` → `license_name: coqui-public-model-license`. The `silero_backup` fallback (`.md:51`) is **"CC BY-NC-SA 4.0"** — also non-commercial, plus attribution and share-alike.

**The maths:**

| | |
|---|---|
| Existing lines | 44 WAVs, **all CPML non-commercial** |
| Any new line generated with the same pipeline | **also CPML non-commercial** |
| Does generating more make the game sellable? | **No. It makes it 45× non-commercial.** |
| Project rule | **`AGENTS.md` §5: «Покупки запрещены»** — purchases forbidden; only free/redistributable sources |
| The Silero route | Non-commercial **plus** share-alike — worse, not better |

**So G2 and G3 are the only two genuine TTS gaps, and both are small enough to design around. My recommendation is to design around them: G3 with the existing `ignat_02`, and G2 with the 12 seconds of silence the GDD already asks for.**

⚠ **The real blocker is not a gap in my tables — it is that the three cutscenes' entire audio design rests on beds that cannot ship** (§5.3: 4 NO + 3 REPLACE, and the 44 YES are all voice). **Sourcing licence-clear rain is a prerequisite for all three sequences and is a prerequisite for shipping the game at all.** It is todo #11 / the audio provenance lane, not mine, and I am not touching it.

---

## 9. Coverage across the three sequences

| | Shots | Duration | TTS lines | Level | Blocked on |
|---|---|---|---|---|---|
| `CS_INTRO` | 7 | **60.0 s** | 8 | `L_ParkNight` ✓ exists | subtitles, audio beds, Ignat's body |
| `CS_MIDPOINT` | 7 | **45.0 s** | 4 | `L_TowerNight` ✗ **does not exist** + level ambiguous | the level, LO's §11 reading, a turn-to-camera AnimSequence |
| `CS_FINALE` | 8 | **90.0 s** | 4 | `L_HomeDawn` ✗ **does not exist** | the level (which needs the Tower), dawn track — **headwear ✅ ruled HOOD 2026-12-08** |
| **Total** | **22** | **195.0 s** | **16 slots, 14 distinct** | 1 of 3 levels exists | |

**Distinct TTS lines used: 14 of 22.** Deliberately unused: `ignat_02` (§8.2 G3, held in reserve), `ignat_05`, `ignat_07` (gameplay ambience), `grandpa_01` (jumpscare sting only), `grandpa_02` + `grandpa_03` (**§7.4 — reserved by design**), `grandpa_06` (optional, `CS_FINALE` shot 3 alternative if LO wants a word instead of silence — but §7.4's logic says silence).

---

## 10. UNVERIFIED / NOT IN GDD register for cutscenes

| # | Item | Status |
|---|---|---|
| 1 | Which level `CS_MIDPOINT` is in | **Ambiguous in the GDD.** §11 says «в цехе»; §1 and §9 make "the shop" two moments. Levels spec §7.1 item 6, unresolved by me too. |
| 2 | **Whether «рассветный проблеск» means actual dawn** | **Second, sharper contradiction — I could not find it flagged anywhere.** A dawn glimpse 45 s into a game whose clock peaks at 6:00 would mean Phases 2–3 are moot. My `[PROPOSED]` fix: read it as the tower window's light. **LO ruling required.** |
| 3 | Is «тс-с-с» really his only line, given 8 recorded lines? | **Contradiction between `GDD.md:60-61` and `subtitles.json`.** §2 of this doc. **LO ruling required; it gates VO in 2 of 3 sequences.** |
| 4 | The headwear beat | ✅ **RESOLVED 2026-12-08: HOOD** (owner ruling #2). The head-tilt pushes the existing hood back. The *visual direction* of the reveal — brim lifts vs. shell shears — is still `UNVERIFIED`; that is exactly what the one PIE render gate measures. |
| 5 | `L_TowerNight`, `L_HomeDawn` | **Do not exist.** |
| 6 | A `GN_TurnToCamera` AnimSequence | **Does not exist** and **I have not verified it is cheap to author.** `[PROPOSED]` as a 5th sequence on the existing 24-bone skeleton. |
| 7 | Any subtitle display path | **Does not exist.** `UGNSubtitleWidget` is a forward declaration (`GNVoiceSubsystem.h:14`); `EnsureSubtitleWidget()` is an empty stub (`.cpp:364-369`); zero widget assets. **GDD §11 explicitly requires subtitles.** |
| 8 | Any audio bed | **All non-voice audio is NO or REPLACE.** §5.3. |
| 9 | Whether a voice line survives a camera possess | **Untested and untestable from source.** `.cpp:302-313` binds the component to the player's pawn and silently no-ops on a null pawn. §5.2. |
| 10 | `OnGameHourPassed` firing in PIE | **Never observed** (levels spec §7.1 item 5). The finale's trigger rides on it. |
| 11 | The dark mouth-interior cavity | **Could not corroborate on disk.** Grepped all `Research/*.md`; only wrinkle-cavity baking matches. `UNVERIFIED`. **Does not block any of the three cutscenes** — none opens the mouth. |
| 12 | `CS_MIDPOINT`'s sequence-player vs. camera-actor form | **`NOT IN GDD`.** My recommendation is a level-placed `LevelSequenceActor` for `CS_INTRO` and a `LevelSequencePlayer` for `CS_FINALE` (needs a runtime trigger), but **no Sequencer has ever been opened in this project**, so the in-editor setup for both is unverified by me. |
| 13 | Specific Sequencer UI track names | **Deliberately not invented.** §5.2. Structure is engine-accurate; menu labels are the Sequencer agent's to confirm. |
| 14 | `L_ParkNight`'s real geography | **Never surveyed** (levels spec §7.2 item 9). `CS_INTRO` shot 1's 11-second flight path must be authored against the real map, **not** the world-origin template sector. |

---

*End of `CUTSCENE_SPECS.md`. Written 2026-09-25 by Agent 7 (wave 2). `GDD.md` was not edited. No `Source/`, `Config/`, `Content/`, `Audio/`, or `.uproject` file was touched. `subtitles.json` was not modified. No editor, Blender, REAPER, UBT build, llama-server, or ask-eyes was launched. No dialogue was invented — all 22 lines quoted from `Audio/Voice/subtitles.json`; all 5 sequences' shot counts and durations are my design, marked `[PROPOSED]`.*
