# OWNER DECISIONS — seven open forks in one place

**Date:** 2026-09-28 · **Scope:** consolidate + re-verify only · **One file written, nothing else touched.**
**Design authority:** `GDD.md` — read in full, **175 lines**.
**Sources re-read:** the six named reports, plus `Research/LORE.md`, `Research/CUTSCENE_SPECS.md`,
and — critically — **`Source/GrandpaNight/GNAudioPlayMap.cpp`**, which none of the six had read.

No C++, editor, level, audio file, `Config/`, or the GDD was modified. Recommendations below are
recommendations. Every one has a case against it, and two of them (Forks 1 and 4) have a third
option that the framing in the briefs did not offer.

---

## 0. Read this first: the line numbers in five of the six reports are stale by exactly +5

The GDD is **175 lines**. `Research/audio_coverage_gap_2026-09-28.md:4` says it read
*"`GDD.md` (170 lines, read in full)"*. It did not. Every one of its ~50 GDD citations is
**5 lines low**, uniformly — a stale revision, not scattered error. Since the offset is
constant, its **conclusions survive**; only its citations are unusable as-is.

`Research/subtitle_retime_2026-09-28.md` used the **current** numbers (`:66`, `:67`, `:59`) and
is clean. The other four reports cite GDD lines sparingly or not at all.

### Verified citation table (all re-derived from the current 175-line file)

| Subject | Stale refs (audio report) | **Correct** | GDD text, verified |
|---|---|---|---|
| Ear / listen mode | `:40` | **`:45`** | «Слушай (зажатый Ctrl / ear-режим)» |
| Movement, 40 m / 120 m | `:41` | **`:46`** | «Дед слышит на 40 м. Бег (Shift) — на 120 м» |
| Flashlight | `:42` | **`:47`** | «ближний (< 9 м) в лицо → мгновенный рывок и джампскейр» |
| Cover / hold breath | `:43` | **`:48`** | «в 3 м — зажми "задержать дыхание" (пробел)» |
| Night clock, 8 min | `:44` | **`:49`** | «фаза 2 — реальные 8 минут до 6:00» |
| **Death = silence** | `:46` | **`:51`** | «Просто тишина и "дождь продолжается" на чёрном» |
| **Win = drying shop** | `:48` | **`:53`** | «Победа игры: 6:00 в сушильном цехе» |
| Carousel opening | `:20` | **`:25`** | «скрипеть мокрая детская карусель» |
| Phase 1 park / Phase 2 factory | `:28` / `:29` | **`:33`** / **`:34`** | — |
| Phase 3 «Утро» (early finale) | `:30` | **`:35`** | «Рассвет сквозь окна цеха… на пороге» |
| Work orders / the street repeats routine | `:32` | **`:37`** | «улица повторяет не злость, а привычку» |
| **«единственная реплика»** | `:61` | **`:66`** | «"тс-с-с" перед рывком — единственная реплика» |
| …carried into §8 | `:62` | **`:67`** | «Сохранилось в §8: … единственная реплика "тс-с-с"» |
| Grandma | `:64-65` | **`:69-70`** | — |
| Tone rule | `:130` | **`:135`** | «сначала звук, потом силуэт, потом лицо» |
| Roadmap audio / UI | `:138` / `:139` | **`:143`** / **`:144`** | — |
| §9 tower (Phase 3, «новая») | `:152` | **`:157`** | — |
| §10 flat (Phase 4, «новая, финал») | `:156` | **`:161`** | — |
| Tower goal | `:154` | **`:159`** | «Цель: пролезть в окно сушильного цеха» |
| **Finale at the entrance** | `:158` | **`:163`** | «Финал: 6:00, Дед снимает кепку у подъезда» |
| CS_INTRO / MIDPOINT / FINALE | `:162` / `:163` / `:164` | **`:167`** / **`:168`** / **`:169`** | — |
| **CHASE_1 = 20 s** | `:168` | **`:173`** | «20с погоня через двор к воротам завода» |
| CHASE_2 | `:169` | **`:174`** | — |

### ⚠ The stale offset is already inside the C++ and its test failure messages

This is not only a documentation problem. `GDD.md:NNN` strings are embedded in source comments
**and in `TestEqual` assertion text**, so a failing test prints a line reference that points at
the wrong sentence. Grep of `Source/GrandpaNight/**` returns both fresh and stale refs in the
same tree:

| File | Stale GDD refs still live | Correct |
|---|---|---|
| `GNThreat.cpp:535` | `GDD.md:168` for the 20-second chase | `:173` |
| `GNThreat.cpp:472` | `GDD.md:45` for the death hook | `:51` |
| `GNChaseTests.cpp:14,55,899,955,967,975,1017` | `GDD.md:168` / `:169` / `:170` | `:173` / `:174` / `:175` |
| `GNChaseTests.cpp:606,609,651,674,676,678` | `GDD.md:41` / `:40` | `:46` |
| `GNFearToolsTests.cpp:160,369,384,493,1043` | `GDD.md:44` / `:42` / `:38` | `:49` / `:47` / `:45` |
| `GNAudioDirector.cpp:931,973,980,1329,1607,2253` | `GDD.md:46` / `:45` | `:46` → `:46`? no — `:46` is correct, `:45` is not |
| `GNShotDirector.cpp:290,416` | `GDD.md:162` / `:163` for the cutscenes | `:167` / `:168` |
| **`GNAudioPlayMap.cpp`** (all ~40 rows) | — | **fully current** `:25,30,33,34,37,44,46,47,49,51,53,66,70,144,159,163,167,168,169,173,174,175` |

`GNAudioPlayMap.cpp` is the one file in the tree whose GDD references are **all** correct. That
is the tell: it was written last, by whoever had the current GDD open. **Treat it as the
project's freshest statement of intent on audio beats.**

---

## 1. The one-screen board

**Five of the seven forks have already been decided in code** by the audio/play-map lane, which
made its calls, wrote its reasoning inline, and flagged them for exactly this ruling. One fork
rests on a premise that is **measurably false**. Two are genuinely open.

| # | Fork | Status on arrival | **Recommendation** | Blocks the next build? |
|---|---|---|---|---|
| 1 | Grandpa speaks 1 line or 8 | **OPEN** (play map defers: `GNAudioPlayMap.cpp:139-142`) | **(C) third option** — `grandpa_01` owns the kill beat; the other 7 become non-terminal VO | No. Gates VO work only |
| 2 | Death stings vs. silence | **DECIDED in code**, deliberately | **Ratify.** Silence stands. Quarantine the 3 stingers | No |
| 3 | Two jumpscares | **DECIDED in code** | **Ratify.** `Stinger_Jumpscare` wins — GDD:51 says *white noise* | No |
| 4 | Finale: drying shop or entrance | **DECIDED in code, as two separate beats** | **Ratify + one-word GDD fix.** Entrance is the finale; the shop is the Phase 2/3 exit | No — but gates `L_HomeDawn`'s build order |
| 5 | Chase cue 60 s vs 20 s | **DECIDED in code** ("the owner's call": `:219-222`) | **(C) re-render loopable at 20 s** | No |
| 6 | BP animation ownership | **OPEN** | **(b) delete the BP's anim half** — one owner, one order | **Yes — the only one that does** |
| 7 | Engine floor orientation | **PREMISE FALSE** | **No decision needed.** Nothing to fix | No |

**Answer to "which actually block the next build":** **only Fork 6.** And it blocks the next
*playable milestone*, not a compile — no fork here is a build input. Fork 6 is blocking for a
specific reason worth stating plainly: **PIE has never run on this machine** (0 PIE markers across
all 12 logs, `threat_anim_diagnosis_2026-09-28.md:36-44`), so neither of Fork 6's two fixes can be
*verified* without an editor wave, and the whole Tower/Home build (`run_tower_home.ps1 -Execute`)
wants the antagonist to move while its eyes are on it.

---

## 2. Fork 1 — Grandpa's voice: one line or eight

### What the GDD says (verified)

- `:66` — «Шёпот-приговор: «тс-с-с» перед рывком — **единственная реплика**.»
- `:67` — «**Сохранилось в §8:** … **единственная реплика «тс-с-с»**.»
- `:59` — the banner marking §3 as partially superseded by §8, resolving conflicts *in §8's favour*.

**A nuance the reports missed, and it matters.** §8 (`:150-155`) is the final Grandpa design and
it says **nothing about voice at all**. So the "one line" rule is not restated in the current
canon; it survives on §3's own survival note at `:67`, and it survives *because* §8 is silent —
`:59` hands conflicts to §8, and there is no conflict to hand over. The rule is weaker than
"§8 says so" and stronger than "§3 is superseded." **It is live, but by default, not by assertion.**

### What is actually wired (verified in source, not in reports)

`GNThreat.cpp:367-393` speaks **four** of eight on state change:

| State | Line | Text — **from `subtitles.json`, not the GDD** |
|---|---|---|
| Stalk | `Grandpa02` `:371` | «Игнаточка...» (`subtitles.json:105`) |
| **Charge** | **`Grandpa03` `:376`** | **«Иди сюда, милый. Не бойся.»** (`subtitles.json:114`) |
| **Attack** | **`Grandpa08` `:382`** | **«Шесть утра? Не дождёшься.»** (`subtitles.json:159`) |
| Retreat | `Grandpa06` `:387` | «Сапоги промокли. Давно промокли.» (`subtitles.json:141`) |
| Wander | — `:390-392` | returns; patrol is ambience |

**Note what that table means for the fork:** the GDD quotes **exactly one** Grandpa line, and it is
`grandpa_01` at `:66`. The other seven texts exist **only** in `subtitles.json` and `Research/LORE.md`
— they are recorded audio, never design text. The disk and the canon are not two readings of one
decision; only one of them was ever a decision.

`GNShotDirector.cpp:59` (`GNNumberedLine(Number, Grandpa01, 8)`) makes all eight *addressable* by
string — but that is a key→enum resolver, not a trigger. **No cutscene names any of them**: there
is no `LevelSequence` in `Content/`. So the brief's "8 lines are wired" is wrong twice over —
**4** are wired, and **0** are in cutscenes.

### Quantified cost

44 WAVs = 22 cues × RU/EN. Grandpa's 8 cues = **16 files**.

| Answer | Files wasted | C++ changes | GDD changes |
|---|---|---|---|
| **(a)** one line total | **14 of 44 (31.8 %)** — 7 cues deleted, RU+EN | 3 `case` deletions | none |
| **(b)** one per kill beat, all 8 stand | 0 | none | amend `:66`/`:67` wording |
| **(c)** `grandpa_01` owns the kill beat | 0 | **2 lines** (`:376` 03→01; `:382` Attack→`None`) | amend `:66`/`:67` wording |

**The bigger cost nobody has priced:** `subtitle_retime_2026-09-28.md` has already written
VoxCPM2 durations into `subtitles.json` for a pack **that is not on disk** (§8, last paragraph).
Deleting 7 cues means re-cutting the manifest, both SRTs, and the `drift_ms` telemetry for a pack
that has not been swapped in. Fork 1 therefore multiplies against the TTS decision
(`tts_evaluation` §4.1 recommends VoxCPM2, Apache-2.0, over XTTS's CPML).

### Options

**(a) Strict — cut to one line.** Honours `:66` literally. Kills 14 files and 3/4 of the existing
wiring. Leaves the game with a man who says "shhh" on a loop; `GDD.md:47` and `:173` both promise
a *jumpscare*, and one 1.15 s sibilant is a thin payload for that.
*Consequence:* the voice pack becomes 30 files and the antagonist becomes a sound effect.

**(b) Amend — one line per kill beat, all eight stand.** Zero waste. But it still puts
«Иди сюда, милый. Не бойся» on the run-up to the lunge and «Шесть утра? Не дождёшься» on the
terminal beat. `audio_coverage_gap:228-231` calls that a tonal inversion — the GDD's horror is that
he is a *habit*, and the ending has him go home (`GDD.md:35`); a villain who taunts turns that
into a scream. **The tension is not about the count. It is about which line lands on the kill.**

**(c) The option the framing missed — split the rule by beat.** `Research/LORE.md:285` already
argues toward «у Деда есть **два разных голоса**» and `:289-291` sorts all eight into three
kinds: *addressed* (02, 03 — «Старик»), *unaddressed monologue* (04-08 — «Ритуал»), and
*the lunge* (01 — «Рывок»). `CUTSCENE_SPECS.md:67` proposes the same read: «Read §3's
«единственная реплика» as being about the jumpscare sting, not about cutscene VO.»
Under (c), `grandpa_01` is the line at the kill, the other seven are non-terminal VO, and
`GDD.md:66` is amended from "his only line" to "his only line **at the kill**".

### Recommendation: **(c)**

It is the only option that satisfies the GDD's *literal* claim about the kill moment while
wasting zero files, and it is the only one that fixes the actual tonal problem — under (c),
`Grandpa03` and `Grandpa08` stop being the two lines the player hears at the two worst moments.
Two `case` edits. `GNAudioPlayMap.cpp:143-144` has already wired a `GrandpaHush` beat to
`Grandpa01`, so the plumbing for (c) is half-built; its comment at `:139-142` explicitly defers
`grandpa_03`/`grandpa_08` to this ruling.

**The case against (c):** it is a canon amendment, and `:66` is a *final* design statement in a
section the document marks as history. If the owner would rather have no amendment at all, (a)
is the honest fallback and 14 files is not a large price for a design that has not shipped.
A weaker (c): if the owner wants the attack beat to have a voice at all, keep `Grandpa08` on
`Attack` and only move `Charge` to `Grandpa01` — one line changed, the "тс-с-с before the lunge"
claim honoured, and the tonal objection to `:66` survives untouched.

---

## 3. Fork 2 — Death stings: three musical files vs. designed silence

### What the GDD says (verified, `:51`, in full)

> **Смерть:** джампскейр — лицо Деда с antag.png враскачку, **белый шум**, красный экран,
> «ИГНАТ, Я СКОВОРОДУ ЗАБЫЛ» — нет. **Просто тишина и «дождь продолжается» на чёрном.**

Three things are specified: a white-noise burst, a red flash, and then **silence plus continuing
rain on black**. A *musical* death sting is specified nowhere.

### Status: already decided in code, on purpose

`GNAudioPlayMap.cpp:245-249`:

```cpp
// GDD.md:51 in full: «Просто тишина и "дождь продолжается" на чёрном».
// This row has NO SFX, NO MUSIC AND NO VOICE, ON PURPOSE. Read the block
// in FireBeat before adding any of the three.
{ EGNBeatCue::DeathSilence, TEXT("DeathSilence"), TEXT("GDD.md:51"),
  NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::None },
```

Grep confirms `STG_Death`, `STG_Lose` and `Stinger_Death` appear **nowhere** in the play map.
They are registered as known clips (`GNAudioDirector.cpp:327-328`) but no beat routes to them.

### Options

**(a) Ratify the silence.** Move the three files to a quarantine folder. Cost: three unused but
perfectly good cues, and the loudest argument *for* keeping them evaporates.
**(b) Wire one stinger under the silence.** GDD:51's silence is *after* the scare, so a sting
landing on the cut is a defensible reading — but it is not what the sentence says.
**(c) Generate the missing asset.** GDD:51 specifies **white noise**, and no white-noise file
exists in either lane. The beat is 4 assets short, not 3 assets over.

### Recommendation: **(a) + (c)**

Ratify the silence — `:51` is unambiguous, and the silence is load-bearing: it is the moment the
game declines to score its own death, which is the same tonal argument that makes Fork 1's
`Grandpa08` wrong. Quarantine the three stingers; they are MIT-licensed ACE-Step output
(`music_generation:275-277`), so quarantining costs nothing and re-enables them later.

Then **generate the white noise that `:51` actually asks for** — a 0.5-1 s unfiltered burst, not
a musical hit. This is the gap the coverage matrix missed by scoring file presence against a
beat that was never asset-backed in the first place. "Дождь продолжается" is already served by
the looping `Rain_Bed_Heavy` / `Rain_Bed_Medium`.

**The case against:** silence on death is a strong choice that costs the player a release
valve, and three finished cues is a lot to bin over a sentence. If the owner wants a sting,
**(b) with `STG_Death` (8 s, −13.27 dBTP — the quietest and therefore the least intrusive of the
three)** is the least damaging way to break `:51`. Note `STG_Lose` is the one to bin either way:
it serves no beat at all, and the GDD has exactly one fail presentation.

---

## 4. Fork 3 — Two jumpscares

### Status: already decided in code, with the reasoning written down

`GNAudioPlayMap.cpp:251-257`:

```cpp
// GDD.md:51's "белый шум" is the SFX lane's Stinger_Jumpscare (0.78 s,
// -1.50 dBTP), NOT the music lane's STG_Jumpscare (5.12 s, 0.00 dBFS).
// Row 27 of the matrix: covered twice, by two lanes, with incompatible peak
// policy. The short one is wired; the musical one deliberately is not, and
// that is an owner decision.
{ EGNBeatCue::Jumpscare, TEXT("Jumpscare"), TEXT("GDD.md:51"),
  NAME_None, 0.0f, false, NAME_None, 0.0f, FName(TEXT("Stinger_Jumpscare")), 0.0f, EGNVoiceLineId::None },
```

The brief's premise — "only the first is wired" — is **true in effect but false in mechanism**:
nothing is "wired" in the C++ sense; a beat row selects one of two files. The decision exists;
it has just never been signed off.

**The decisive argument is one the reports made only in passing:** GDD:51 specifies
**«белый шум»** — white noise. `Stinger_Jumpscare` (0.78 s, procedural, −1.50 dBTP) is a short
noise transient. `STG_Jumpscare` is a 5.12 s *composed cue* with a musical tail. They are not
two answers to the same question; only one of them is an answer to the question the GDD asked.

### Options

**(a) `Stinger_Jumpscare` (0.78 s).** Already chosen in code. Matches «белый шум». Risk: 0.78 s
is very short for a beat that GDD:47 sells as «мгновенный рывок и джампскейр» — it may read as a
click rather than a scare, and **nobody has listened to it**.
**(b) `STG_Jumpscare` (5.12 s).** Impact plus tail, a real composed scare. It contradicts
«белый шум», and it needs a trim: `music_delivery:296-297` notes it is 5.120 s against the 4 s
requested and says "trim if not wanted."
**(c) Layer them** — noise transient into the head of the musical cue. Best result, and the only
option needing a new render.

### Recommendation: **ratify (a) now; plan (c).**

Ratifying costs nothing and unblocks the beat. Then listen: the 0.78 s figure is the one number
in this fork that argues against the GDD, and it is *unheard*. If it lands thin, the honest fix
is (c) — a 4 s trim of `STG_Jumpscare` with `Stinger_Jumpscare` layered at the front, which
satisfies both «белый шум» and the composed-scare ambition. A re-prompt is ~25 s of compute
(`music_generation:328-329`), so (c) is cheap once (a) is ratified.

**The case against:** `STG_Jumpscare` is the only asset in the project built by a model
specifically chosen for musical quality, and spending it on a jump-scare-then-silence beat
(`:51`) may waste the best thing the music lane produced. A 5.12 s composed cue into a hard cut
to black is a genuinely strong moment. The GDD says *white noise*; the GDD also says the face
«враскачку» — shaking — and 0.78 s of noise does not sell a face filling the screen.

---

## 5. Fork 4 — Finale: drying shop or the entrance

### This is not a contradiction. It is one beat described twice, in two phases.

The coverage report marked this `UNSPECIFIED` and declined to guess (`audio_coverage_gap:246`).
Re-reading the three passages side by side, they are not in conflict — they are **two different
passages, in sections of different age**, describing **two different phases**:

| Line | Section | Says |
|---|---|---|
| `:53` | **§2 core loop** | «**Победа игры:** 6:00 **в сушильном цехе**» |
| `:35` | **§1 Phase 3 «Утро»** | «Рассвет сквозь окна **цеха**. Дед останавливается **на пороге**…» |
| `:159` | **§9 Phase 3 (новая)** | «Цель: пролезть в окно **сушильного цеха**» |
| `:163` | **§10 Phase 4 (новая, финал)** | «**Финал:** 6:00, Дед снимает кепку **у подъезда**…» |
| `:169` | **§11 CS_FINALE** | «Дед **у подъезда** снимает кепку → уходит в парк…» |

Three structural facts settle it:

1. **§10 is the only section whose own heading says «финал»** — `:161` reads
   `## 10. ФАЗА 4 — «ДОМ» (новая, финал)`. §9 (`:157`) is «(новая)» with no such claim.
2. **§9 and §10 are the two newest sections** and both carry the «(новая)» marker. `:53` is in
   §2, written before either existed, and is the *core loop*, i.e. a summary — not a location spec.
3. **The phase numbering itself proves the document grew.** `:35` calls the shop ending
   «Фаза 3»; `:157` re-uses «Фаза 3» for the tower; `:161` makes the flat «Фаза 4». A document
   that renumbers its own phases mid-text is a document whose early beat list predates its late
   sections.

**The play map already made this call, and made it consistently** — by treating them as two
beats. `GNAudioPlayMap.cpp:242-243` routes `DawnWin` → `STG_Win_Dawn` citing `GDD.md:53` (the
shop), and `:268-269` routes `CutsceneFinale` → `CS_FINALE_Escape_Dawn` citing `GDD.md:169`
(the entrance). Two cues, two beats, no collision. `CUTSCENE_SPECS.md:320` independently assigns
`CS_FINALE` to `L_HomeDawn` "in full."

### What is genuinely UNSPECIFIED

Whether the drying shop is *also* a win state. The clean model: `:53` is the Phase 2/3 exit
(6:00 in the shop → tower → flat), and the **game** is won at `:163` (6:00 at the entrance).
The audio already assumes exactly this. `GDD.md:53`'s label «Победа игры» is then simply
mis-worded.

### Options

**(a) Entrance is the finale; the shop is the mid-point.** Matches `:35`, `:159`, `:163`, `:169`,
`CUTSCENE_SPECS.md:320` and the existing play map. Cost: one GDD edit — change `:53`'s
«Победа игры» to «Победа фазы 2/3». **Four passages and two code rows already agree.**
**(b) Drying shop is the finale.** Matches `:53` only. Cost: contradicts three later passages,
un-builds `L_HomeDawn` (the level `LEVELS_TOWER_HOMEDAWN_SPEC.md` gates on the Tower and puts
`CS_FINALE` in), and strands `CS_FINALE_Escape_Dawn`.
**(c) Both are wins; the shop ends Phase 2 and the flat ends the game.** This is (a) stated
honestly, and it is what the code does.

### Recommendation: **(a), implemented as (c).**

The weight is 4 passages and 2 code rows to 1, the newer passages carry an explicit «финал»
label, and the audio lane independently reached the same split without being asked.

**The case against — and it is a real one:** this rests on a *convention*, not on a stated rule.
`GDD.md:59` states a supersession rule for §3 vs §8, and **no equivalent rule exists for
§1/§2 vs §9/§10**. I am inferring that «(новая)» marks recency from two headings. If the owner
intends `:53` as the literal, final win condition, then `L_HomeDawn` is a fifth location bolted
onto a three-phase game, `CHASE_2` (`:174`, tower) has nowhere to deliver the player, and the
whole Tower/Home pair is optional. That is a much bigger design change than a GDD edit, and it
is the owner's call, not mine. **If the answer is (b), stop and re-plan the level count first.**

---

## 6. Fork 5 — Chase cue: 60 s of music for a 20 s beat

### What the GDD says (verified)

- `:173` — «подъезд закрыт на замок → **20с погоня** через двор к воротам завода: Дед в Charge,
  стамина-спринт (Shift только в chase), heartbeat-музыка.»
- `:175` — «**Провал погони если Дед потерял (дистанция + время)**.»

`MUS_Chase_1.wav` is **60.000 s**. 3× over.

### What the code already did (and what it means that no report saw)

`GNAudioPlayMap.cpp:219-222` cites `:173` correctly and says: *"Left as the file, because
re-cutting a generated cue is the owner's call. The beat stops it at the chase's own resolution,
so the overshoot is bounded by the chase beat, not the file."* It routes the cue through the
**bed** slot (`:226`), and `GNAudioDirector.cpp:320` registers `MUS_Chase_1` with
**`bLooped = true`** — re-queued on a circular timeline by `PumpVoiceLoop`, per the comment at
`:307-317`.

So the shipped behaviour is: **a 60 s cue played as a loop, cut by whatever the chase resolves to.**
`GDD.md:175` makes the chase variable — it ends when Grandpa loses you, by distance *and* time —
so the 60 s is a **ceiling**, not a duration, and a chase that outlasts 60 s restarts the cue
from its first sample. `StopMusicBed` fades the bus rather than hard-cutting, so the 20 s case
is a fade-out 20 s into a 60 s piece.

This also retires an option the reports treated as live: routing the chase through
`PlayMusicOneShot` instead (`GNAudioDirector.cpp:1287`). `SetMusicBed` refuses non-looped clips
loudly (`:1216-1222`), and the director has already declared both chases loopable, so the bed
path is the *only* path that works. The chases are beds, full stop.

### Options

**(a) Trim the cue to 20 s.** Honours `:173` literally. Cost: 40 s of composed material discarded;
`MUS_Chase_1` stays `bLooped = true` and a 20 s loop that plays once is indistinguishable from a
20 s one-shot. Cheap — a re-prompt is ~25 s of compute (`music_generation:328-329`).
**(b) Extend the beat to 60 s.** Contradicts `:173`, and makes the *failure* state — being caught
— wait 60 s, which is a long time to be hunted.
**(c) Re-render loopable with a 20 s wrap.** Matches both `:173` and `:175`: 20 s is the designed
success duration, 60 s the ceiling, and a real loop seam means an over-long chase cycles cleanly
instead of restarting on a hard sample. The machinery is proven — 4 s equal-power crossfade,
seam measured at **0.0 exact** and re-verified after dither (`music_delivery:83-90`).

### Recommendation: **(c).**

`:175` is the reason, and none of the six reports used it. The chase is **variable-length by
design**, so a fixed 20 s cue and a fixed 60 s cue are both wrong answers to a question the GDD
already answered: the music should be a 20 s loop with a 60 s ceiling. Option (c) is the only
one that satisfies both `:173` and `:175` simultaneously, and the loop-wrap tooling is already
built and double-verified, so it is the cheapest of the three in effort despite sounding like the
most elaborate.

**The case against:** a 20 s loop of a 60 s AI-generated cue is 40 s of material you paid for and
will never hear, and looped chase music is a worn device. Option (a) is simpler, discards the
tail honestly, and — given that **nobody has listened to any of this music**
(`music_generation:231-234`) — may be the wiser order of operations: *listen first, then decide
whether there is anything in seconds 20-60 worth preserving.* **This is the lowest-priority fork
in the document.** It cannot matter until a single audio asset is imported, and Fork 2's
quarantine decision does not touch it.

---

## 7. Fork 6 — BP animation ownership · **the only fork that blocks**

### What the code does

`GNThreat.cpp:444` calls `PlayAnimForState(NewState)` — the C++ resolves and plays the state
animation. 57 lines later, `:501` calls `OnStateChanged(NewState)`, a
`BlueprintImplementableEvent` (`GNThreat.h:246-247`). Its own comment at `:442-443` states the
intent: *"OnStateChanged still runs last, at the bottom of this function, so the C++-before-
Blueprint ordering holds."* **The ordering is correct. The problem is that there are two drivers,
and the second one wins.**

The C++ side is **proven working**: 🚨 **the citation given here is `UNVERIFIED` —
`NightWithGrandpa.log:4215-4217` cannot be opened** (that log is 3646 lines; it does not reach
4215), and `live='None'` appears in **0 of the 13** logs in `Saved\Logs\` (swept this session).
**The claim itself is fine and is now provable from a citation that does exist:**
`NightWithGrandpa_2.log:3304` — `threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1
len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'` — shows `seq=… len=2.97s` with
`mode=1` **and a populated `live=`**, which is stronger than the old line: resolve, load,
`SetAnimationMode(AnimationSingleNode)` *and* playback all took. The "don't read `live=` as a
verdict without checking it" caution from `threat_anim_diagnosis` §3.2 still stands, but that
section's own evidence is unverifiable — cite `NightWithGrandpa_2.log:3304`, not `:4215-4217`.

`BP_Threat.uasset`'s name table contains `K2Node_Event_NewState`, `K2Node_SwitchEnum`,
`PlayAnimation`, and references to `Charge` / `Grab` / `Walk` — **and no `Idle`**.

### ⚠ The premise in the brief is unconfirmed, and differs from the only sourced analysis

The brief says the BP "overwrites C++'s `Idle` with `Walk` … so he moonwalks."
`threat_anim_diagnosis:305-310` says the Wander branch's pin is **unconnected or null**, so
`PlayAnimation` runs `SetAnimation(nullptr)` and **wipes the Idle** — symptom: *nothing moves*,
not a moonwalk. A moonwalk requires the Wander branch to resolve to `Walk`, which requires the
pin to be **wired** — the opposite of the report's hypothesis, and the report is explicit that it
**cannot read pin values from the binary**: *"Do not build on the pin-value guess."* One editor
glance settles it (`threat_anim_diagnosis:357-362`).

Both shapes have the same cause and the same cure direction. What differs is the **scope of the
race**: if Wander→null, only the Wander branch is broken and 4 branches may be fine; if
Wander→Walk, the whole five-branch table is live and only Wander is visibly wrong.

### Options

**(a) One pin — set the Wander branch to `Idle`.** Ten seconds in the editor. But it leaves
**two** drivers and a five-branch race where **four** branches remain unverified. It also creates
a permanent sync obligation between `GNThreat.cpp:504-546` and a Blueprint table, with no test
covering either. And it is invisible to review: nobody diffs a `.uasset` pin against C++.
**(b) Delete the BP's animation half** — 7 `PlayAnimation` nodes and the `SwitchEnum` — leaving
`OnStateChanged` to do audio only. C++ already owns anim and is proven to resolve it. One owner,
one order. The BP's *other* obligation is untouched: `GNThreat.cpp:437-443` assigns the
`OnAttackLunge` un-hide to `OnStateChanged`'s sibling `OnAttackLunge` event, a different graph.

### Recommendation: **(b).**

C++ is the proven owner; the BP anim half is the newcomer; the diagnosis's own prescription is
*"Do not add a second C++ driver. One owner, one order."* Option (a) treats a symptom of a
structural fault and leaves four undiscovered instances of the same fault. (b) is also
reviewable — after it, the anim state machine is entirely in one file with a log line per
transition.

**The case against:** (b) discards Blueprint work, and if the BP's `SwitchEnum` turns out to be
driving something *besides* `AnimationAsset` — an FX trigger, a socket change — deleting the
branch silently removes it. `threat_anim_diagnosis:418-421` lists "the BP graph's real topology"
as unknown for exactly this reason. **So: read the graph before deleting it.** If the branch
does more than anim, the correct fix is (a) *plus* deleting only the `AnimationAsset` connections,
which is a middle option neither side of the brief offered.

**Cost, and the real blocker.** The deletion is minutes. Verification is not: it needs the first
PIE session this project has ever had (0 markers across 12 logs), plus the screenshot gate
(`view_selected`, MATERIAL, two frames 0.5 s apart — a correct log line cannot be faked by a
stopped pose). **This is the fork that should own the next editor wave**, and it should be
verified *before* `run_tower_home.ps1 -Execute` opens a level with a moonwalking antagonist in it.

---

## 8. Fork 7 — Engine floor orientation · **the premise is false**

The brief asks me to choose between "the ground is oversized" and "the house is a doll's house,"
and asserts these are the same class of error sharing a cause. **Neither half survives
measurement.** I checked the OBJ bytes, not the reports.

### Measured: `L_HomeDawn`'s ground is not 29 m

| Mesh | Measured extent | Size |
|---|---|---|
| `SM_Home_Courtyard` | X −120…**1520.04**, Y **−1280**…−139.62 | **14.0 × 11.0 m** |
| `SM_Home_Floor` | X 0…**1560**, Y −160…640 | 15.6 × 8.0 m |
| `SM_Home_Walls` | X −26.20…1586.62, Y −186.20…666.61 | **≈ 15.9 × 19.5 m** |
| Rooms | H4 main 5.4 × 4.6 m · H3 kitchen 3.2 × 3.0 m · H2 corridor 7.0 × 1.8 m | 1.6–7.0 m |

A sweep of all 18 `SM_Home_*.obj` files for any vertex coordinate **at or beyond 1600 cm** returns
**zero matches** — nothing in `L_HomeDawn` even reaches 16 m, let alone 29 m. (A 2900 cm ground
would put vertices at ±1450 if origin-centred or 0…2900 if cornered; neither exists, and the
largest coordinate anywhere in the set is `SM_Home_Walls` x = 1586.62.) The literal `2900` also
appears in **no** file under `_staging/`. There is no 29 m anything in `L_HomeDawn`. The largest
single dimension in the whole generated set belongs to the **Tower** — 32.7 m overall
(`level_generation_audit:374`), with its Z7 bridge and window-glow mesh reaching x ≈ 2657 at
z ≈ 1980-2160, which is the top deck, not a floor.

The rooms are not 3–7 m inside a 29 m ground; the courtyard is 14 × 11 m and the main room is
5.4 × 4.6 m. That is a normal Soviet courtyard-well blockout.

### Measured: the Factory has no 29 m walls and no floor gap

The four perimeter walls are `StaticMeshActor_11..14` — BasicShapes **Cubes at x/y = ±6000**, a
**120 m** span, not 29 m. And the "30 m uncovered perimeter band" defect is a **documented
false claim**: `Research/CLAIMS_LEDGER.md:1891-1906` measured it and refuted it. The floor is
`StaticMeshActor_10`, mesh `/Engine/BasicShapes/Plane`, actor scale `(120,120,1)`; the Plane's
base mesh is 100 × 100 cm (i.e. **±50**, not ±100), so at scale 120 the floor spans **±6000** and
meets all four walls **exactly**. Acting on the old claim would have *created* a real hole in the
floor. `Research/DOCS_TRUTH_AUDIT.md:42` (K-1) still carries both verdicts unreconciled.

### Recommendation: **no decision. Close the item.**

The one live residual is not a scale defect but a **docs** defect: `DOCS_TRUTH_AUDIT.md:42` leaves
the factory floor gap recorded as an open blocker and refuted at the same time. That should be
struck so the next agent does not re-open it. The genuinely oversized thing in the Factory is
**design**, not geometry — a 120 m × 120 m hall for a cobbler's drying shop with four shelves and
six machine blocks. That is a level-design question, not a units question, and I am not putting
it in this document as a fork.

---

## 9. Claims from the six reports that did not survive verification

The brief said at least two were wrong. There are **six**.

1. **🔴 `subtitle_retime_2026-09-28.md:336` cites `CUTSCENE_SPECS.md:958`.** That file is **462
   lines**. Line 958 does not exist. The escalation it means is real and is at
   `CUTSCENE_SPECS.md:51` ("This gates `CS_MIDPOINT` and `CS_FINALE`") and `:65` («LO ruling
   required»). Substance correct; the line number is invented.
2. **🔴 `audio_coverage_gap_2026-09-28.md:4` — "GDD.md (170 lines, read in full)".** It is
   **175 lines**, and ~50 of its citations are 5 low. See §0.
3. **🟠 `audio_coverage_gap:71`** (row 16) sends the reader to "row 37" for the finale-location
   contradiction. Row 37 is the work-order wall. The contradiction is in **§3c**.
4. **🟠 `audio_coverage_gap:90`** (row 35) states the voice map as `GNThreat.cpp:371,376,382,387`
   and the GDD as `:61`,`:62`. The code lines are correct; the GDD lines are `:66`,`:67`.
5. **🟠 `audio_coverage_gap:229-247`** (and the TTS report) describe `grandpa_03`/`grandpa_08` as
   reachable and load-bearing. Correct — but the framing that the pack is otherwise unwired is
   now out of date: `GNAudioPlayMap.cpp:143-154, :162-170` **has since added triggers for
   `Grandpa01`, `05`, `06`, `07` and all four Grandma lines**, and the P0 backlog item
   *"Wire `grandpa_01` to `Charge`"* is done. That file is not in `AGENTS.md` §1's class list.
6. **🟡 `audio_coverage_gap:36` and §0 — "the C++ source contains zero calls to any sound-playback
   API" / "the 61 non-voice files are unreachable."** Was true when written; **is not true now.**
   `UGNAudioDirector::SetMusicBed` (`GNAudioDirector.cpp:1189`) and `PlayMusicOneShot` (`:1287`)
   exist, driven by `GNAudioPlayMap.cpp:376,383`, with `gn.audio.music` / `gn.audio.stinger`
   console commands. The grep that found zero was scoped to the module root and `Character/`,
   which cannot see a file that *calls* `SetMusicBed` without *being* a playback API call. **This
   is the most consequential correction in this document** — it changes what "unreachable" means
   for the whole music lane.

**On the brief's own two premises:** Fork 1's "8 lines are wired" → **4** are (and 0 in cutscenes).
Fork 3's "only the first is wired" → neither is "wired"; a beat row selects one of two files.
Fork 4's framing as a contradiction → two passages, two phases, and the code already splits them.
Fork 7's 29 m figures → do not exist.

---

## 10. What I could not verify

- **No audio was listened to.** Every statement about whether a cue *sounds* right is inherited
  from `music_generation:231-234`'s own disclosure, not my judgement. This is load-bearing for
  Fork 5 (is there anything in seconds 20-60 worth keeping?) and Fork 3 (is 0.78 s thin?).
- **No `.umap` or `.uasset` was opened.** Fork 6's Wander-branch pin and the BP's real graph
  topology are **UNVERIFIED** — name tables give node and pin names, never wiring.
- **No editor, no MCP, no build, no PIE.** Fork 6's verification is entirely unexercised.
- **The claim that `grandpa_01` has no trigger is now stale**: `GNAudioPlayMap.cpp:143-144`
  defines a `GrandpaHush` beat carrying it, but `GrandpaHush` appears **exactly once** in the
  tree — its own definition. **No C++ raises that beat**, so the line is still not fired by
  gameplay. Whether the audio lane's beat rows are reached from gameplay at all
  (`FireBeat` callers) I did not trace; it is the single most useful thing to check next.
- **The VoxCPM2 pack is still not on disk.** `Audio/Voice/` holds the XTTS WAVs while
  `subtitles.json` describes VoxCPM2 durations, so `drift_ms` currently reads ≈ −0.5 s on most
  lines. `subtitle_retime:376-385` flagged this correctly. **Fork 1 multiplies against it.**

---

## 11. The decision sheet

Copy this block, fill the right column, and nothing else needs re-deriving.

| # | Decision | Options | **Your call** | Cost if chosen |
|---|---|---|---|---|
| 1 | Grandpa's voice | (a) 1 line / (b) 8 stand / **(c) `grandpa_01` owns the kill** | | 2 `case` edits + `GDD.md:66,67` wording |
| 2 | Death stings | **(a) ratify silence** / (b) one stinger / (c) + generate white noise | | Quarantine 3 files; 1 new SFX |
| 3 | Jumpscare | **(a) `Stinger_Jumpscare`** / (b) `STG_Jumpscare` / (c) layer | | Ratify = free; (c) = 1 re-prompt |
| 4 | Finale | **(a)/(c) entrance, shop is mid-point** / (b) drying shop | | One word in `GDD.md:53` — **or re-plan the level count** |
| 5 | Chase cue | (a) trim to 20 s / (b) beat to 60 s / **(c) 20 s loop, 60 s ceiling** | | ~25 s compute + 1 postprocess run |
| 6 | BP anim | (a) one pin / **(b) delete the anim half** | | Minutes — **but needs the first PIE ever** |
| 7 | Floor orientation | **no decision — premise false** | | Strike `DOCS_TRUTH_AUDIT.md:42` |

### Do these three things first, in this order

1. **Fork 6, in the next editor wave** — it is the only blocker, and it wants the same session
   that gets `L_TowerNight` built and verified. Read the `SwitchEnum` Wander pin (10 s, splits
   the whole diagnosis) **before** deleting anything.
2. **Fork 4** — it is a one-word GDD edit if (a), but if the answer is (b) it re-plans the level
   count, and every level lane is downstream of it. Decide before `L_HomeDawn` is built, not after.
3. **Fork 1** — it is the only fork that multiplies against pending work (the un-swapped VoxCPM2
   pack, the two stale SRTs, and the `drift_ms` telemetry). It gates no build and should be
   decided with the TTS pack decision in the same conversation.

**Everything else can wait for an ear.** Forks 2, 3 and 5 are already implemented in code and
already consistent with the GDD. They need ratification, not engineering — and ratification is
cheaper after someone has listened to the music lane, which no one has.
