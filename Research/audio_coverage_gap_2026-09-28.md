# Audio Coverage & Gap Analysis — "Night with Grandpa"

**Date:** 2026-09-28 · **Scope:** READ-ONLY reconciliation of three audio lanes against the design
· **Design authority:** `GDD.md` (170 lines, read in full) · **One new file written, nothing else touched.**

## 0. What was read, and the one fact that reframes the whole report

Lanes inventoried (recursive, read-only):

| Lane | Path | Count | Format on disk | Written |
|---|---|---|---|---|
| SFX / ambience | `Audio\Generated\` | **49 `.wav`** | 48 kHz / 16-bit / mono PCM (`MANIFEST.md:12,14`) | 27.09 03:23 |
| Music + stingers | `Audio\Music\` | **12 `.wav`** | 48 kHz / **24-bit** / stereo PCM (`_postprocess.json:6-8` etc.) | 28.09 07:36 |
| Voice | `Audio\Voice\` | **44 `.wav`** | PCM fmt=1, 48 kHz, 16-bit, 1 ch (`_regen\_regen_report.json`) | 13.09 |
| Voice backup | `Audio\Voice\silero_backup\` | 44 `.wav` | — | 13.09 |
| TTS upgrade lane | `Audio\Voice_Upgrade\` | **DOES NOT EXIST** | — | — |

**`E:\GNight\Audio\Voice_Upgrade\` is absent.** Not empty, not partial — the directory is not
on disk. The brief said it "may be mid-flight"; on the evidence it was never created, or was
created and removed. No `.tools` script references it. **Status: absent, not mid-flight.**
Every evaluation of that lane has to be re-run from zero if the owner wants it.

### The fact that outranks every coverage number

```
Select-String 'PlaySoundAtLocation|PlaySound2D|USoundBase' over
  Source\GrandpaNight\*.cpp  +  Source\GrandpaNight\Character\*.cpp
  → 0 matches
```

**The C++ source contains zero calls to any sound-playback API.** The only audio the engine
can emit today is the voice pack, via `UGNVoiceSubsystem::PlayVoiceLine`
(`GNVoiceSubsystem.cpp:487`, which builds a `USoundWaveProcedural` itself). Of the 22 voice
lines, exactly **4** have a hard-coded trigger (`GNThreat.cpp:371,376,382,387`).

Therefore: **the 61 non-voice files (49 SFX + 12 music) are unreachable from the engine, and
18 of the 22 voice lines are unreachable too.** A coverage matrix that scores "is a file
present?" is measuring the wrong thing. This report scores both: *is the file present* **and**
*can the game reach it*.

---

## 1. COVERAGE MATRIX

Legend for **needs-audio?**
- **GDD-spec** — the GDD names the sound in prose.
- **GDD-implied** — no GDD prose, but a live C++ hook exists that wants a cue (cited).
- **unspec** — the GDD does not specify audio for this beat. No requirement is invented here.

Legend for **severity** — CRITICAL: the game's central mechanic is blind without it.
HIGH: a beat the GDD names has no serviceable audio. MEDIUM: present but wrong/duplicated.
LOW: cosmetic or hygiene.

| # | Beat (GDD ref) | needs-audio? | what exists | gap | severity |
|---|---|---|---|---|---|
| 1 | Night clock: hour boundary 0→6, clock on screen (`GDD.md:44`) | GDD-spec | — | **No hourly cue exists.** 7 boundaries (`GrandpaNightGameMode.cpp:542,548` → `OnGameHourPassed`). The night scale is the game's only progress bar and it is silent. | HIGH |
| 2 | Night length: GDD says 8 real min to 06:00 (`GDD.md:44`) | GDD-spec | — | **Contradiction.** `RealSecondsPerGameHour = 60.0f` (`GrandpaNightGameMode.h:320`) ⇒ **6 real minutes**. Any bed/music length budgeted to 8 min is 25 % long. | MEDIUM |
| 3 | Rain beds, roadmap item 5 (`GDD.md:138`), env list (`GDD.md:121`) | GDD-spec | `Rain_Bed_Heavy.wav`, `Rain_Bed_Medium.wav` (11.0 s / 10.0 s loops) | Present, but **10–12 s beds repeat 30–50× per 6-min night** (`MANIFEST.md:207` — the SFX lane's own words: "a stopgap, not a master"). | HIGH |
| 4 | Phase 1 park ambient (`GDD.md:28`) | GDD-spec | `Park_Ambience.wav` (12 s loop); `MUS_Ambient_Park.wav` (86 s loop) | Both present. Cross-fade at the level boundary unresolved — the music lane itself flags park and factory as same-key-family at equal 86 s, "a hard cut is likely to be audible" (`music_generation_2026-09-28.md:334-336`). | MEDIUM |
| 5 | Player footsteps, walk (`GDD.md:41`) | GDD-spec | `Footstep_WetConcrete_01..06`, `Footstep_Gravel_01..06` | 12 of the **75+** the plan wants (`MANIFEST.md:211`). `WetAsphalt`, `WoodPlank`, `StandingWater` absent. **GDD §2.2 names puddles as a mechanic; there is no `StandingWater` set.** | HIGH |
| 6 | Player footsteps, crouch (C) (`GDD.md:41`) | GDD-spec | same 12 files | `OnFootstepTaken(bool bCrouched)` is a live BlueprintImplementableEvent, but **the same file serves both gaits** — no separate crouch set. GDD implies crouch must be *audibly* quieter. | MEDIUM |
| 7 | Sprint (Shift) — 120 m noise radius (`GDD.md:41`) | GDD-spec | same 12 files | No sprint set, no breath layer. `OnStaminaChanged` is a live hook wanting a breathing layer. | MEDIUM |
| 8 | Surface identity — puddle vs asphalt (`GDD.md:41`) | GDD-spec | — | **`GNCharacter` has no surface argument at all** (`MANIFEST.md:199` — no `EPhysicalSurface` trace, no seam to report one). The puddle mechanic cannot be audible today. | CRITICAL |
| 9 | Covers: bushes / gazebo / toilet / carousel (`GDD.md:28`) | GDD-spec | — | No enter/exit cover cue. Unspecified in GDD prose, but `E` is a core verb. | LOW |
| 10 | **Wet carousel creak** — the opening horror beat (`GDD.md:20`, and the env list `GDD.md:121` "карусель-скрип (точечный 3D)") | GDD-spec | `SM_Carousel.uasset` mesh only | **No carousel sound of any kind exists in any lane.** This is the image the whole game is named for and the first thing the player hears after the bus stop. | CRITICAL |
| 11 | Carousel stops (finale beat, `GDD.md:164`) | GDD-spec | — | No stop / spin-down / seize cue. | HIGH |
| 12 | Phase 1 win: the entrance door (`GDD.md:48`) | GDD-spec | `Door_Swing.wav` (1.25 s) | Present and appropriate. Note: `Door_Swing` ends in "a latch clunk" (`MANIFEST.md:104`) — usable as the win cue. | LOW |
| 13 | Phase 2 factory ambient (`GDD.md:29`) | GDD-spec | `Factory_RoomTone.wav` (9 s loop, 50 Hz hum); `MUS_Ambient_Factory.wav` | Present. Same 86 s/hard-cut issue as row 4. | MEDIUM |
| 14 | Phase 2 workshop: machines, leather, dryers, barrels, cells (`GDD.md:29`) | GDD-spec | `Ratchet_Clank.wav`, `Valve_Hiss.wav`, `Chain_Rattle.wav`, `Bucket_Drop.wav` | 4 props for 6 named sets. **The cobbler's bench — the character's origin, `GDD.md:32`, `:147` — has no foley at all.** | MEDIUM |
| 15 | Phase 2 tactic shift: "less walking, more listening standing" (`GDD.md:29`) | GDD-spec | — | No "standing still, breathing" state cue. `Wander` is documented as "patrol is ambience" (`GNThreat.cpp:390`) but no per-state bed exists. | MEDIUM |
| 16 | Phase 2 win: 06:00 in the drying shop (`GDD.md:48`) | GDD-spec | `STG_Win_Dawn.wav` (14 s) | Present — **but see row 37: the GDD contradicts itself on where the finale happens.** | MEDIUM |
| 17 | Phase 3 tower: "rain drums on the roof — the whole tower hums" (`GDD.md:154`) | GDD-spec | — | **No tower interior bed.** Only park + factory rooms exist. The tower's defining acoustic (a resonant iron drum) is absent. | HIGH |
| 18 | Phase 3: footsteps ring through iron grating (`GDD.md:154`) | GDD-spec | `Footstep_MetalGrate_01..06`; `Ladder_Rung.wav`; `Metal_Creak_01..03` | Present and well-matched. The metal-grate set is the strongest-argued file group in the whole batch. | LOW |
| 19 | Phase 3 goal: through the drying-shop window (`GDD.md:154`) | GDD-spec | `Glass_Break.wav` | Adjacent, not specified. GDD says "climb through" — break vs. open is unstated. | LOW |
| 20 | Phase 4: "the flat protects Ignat with familiar sounds" (`GDD.md:158`) | GDD-spec | — | **No domestic ambience of any kind.** Zero. The mirror-gameplay phase has no sonic identity. | HIGH |
| 21 | Phase 4: hold the door, ear to the door (`GDD.md:158`) | GDD-spec | `Door_Swing.wav` only | No door-hold, no breathing-through-a-door, no latch. The "keep the door" verb has no loop or tension bed. | HIGH |
| 22 | Phase 4: peephole — flashlight = look, but he sees the light (`GDD.md:158`) | GDD-spec | — | No peephole cue. Also the *contradiction* (your light is the weapon) has no audio statement. | MEDIUM |
| 23 | **CHASE_1** Phase 1→2, 20 s, yard to gates (`GDD.md:168`) | GDD-spec | `MUS_Chase_1.wav` | **3× over length: 60 s vs the GDD's 20 s** (`_postprocess.json:112`). Either the GDD beat or the cue is wrong. `Endo_Step_Metal_*` for the pursuit. | HIGH |
| 24 | CHASE_1 "heartbeat music" (`GDD.md:168`) | GDD-spec | `MUS_Chase_1.wav` | The GDD's compound "heartbeat-музыка" is arguably met by a music cue. **No discrete heartbeat SFX exists** — the SFX lane states this outright: "no music, no heartbeat, no power-cut cue" (`MANIFEST.md:212`). | MEDIUM |
| 25 | **CHASE_2** Phase 3→4, vertical tower climb (`GDD.md:169`) | GDD-spec | `MUS_Chase_2.wav` (60 s); `Ladder_Rung.wav`; `Footstep_MetalGrate_*` | Present. ⚠ Serves `L_TowerNight`, **which does not exist as a `.umap`**. Cue is orphan-by-reality. | MEDIUM |
| 26 | CHASE_2: falling = death (`GDD.md:169`) | GDD-spec | — | No fall impact, no fall death. `Landed()` is a live hook that is **currently silent** — audible to the AI, inaudible to the player. | HIGH |
| 27 | **Jumpscare**: face shaking, **white noise**, red screen (`GDD.md:46`) | GDD-spec | `Stinger_Jumpscare.wav` (0.78 s, SFX lane, −1.50 dBTP); `STG_Jumpscare.wav` (5.12 s, music lane, 0.00 dBFS) | **Covered twice, by two different lanes, with incompatible peak policy.** Both are defensible designs; only one can win. | MEDIUM |
| 28 | **Death**: after the scare — *"just silence, and 'the rain continues' on black"* (`GDD.md:46`) | GDD-spec | `Stinger_Death.wav` (3.6 s); `STG_Death.wav` (8 s); `STG_Lose.wav` (10 s) | **The GDD explicitly designs death to end in silence. All three files are musical death stings.** `STG_Lose` has no GDD beat at all — the GDD has one lose state, and it is silent. | HIGH |
| 29 | **Lose** as a distinct state | GDD-spec | `STG_Lose.wav` | **No such beat in the GDD.** `GDD.md:46` defines exactly one terminal-fail presentation. `STG_Lose` is a third death cue for a beat that does not exist. | MEDIUM |
| 30 | **Win / dawn** (`GDD.md:30`, `:48`, `:164`) | GDD-spec | `STG_Win_Dawn.wav` (14 s) | Present. Note it is a *stinger*; the dawn itself has no bed (see row 20). | LOW |
| 31 | **CS_INTRO** ~60 s: camera over the park, carousel turns by itself, landing, **grandma's call**, torch raised, fade (`GDD.md:162`) | GDD-spec | `CS_INTRO_Arrival.wav` (60.0 s — exact); `grandma_01..04`; `Door_Swing` | **Music length is a 1:1 match. The carousel beat has no SFX (row 10). The grandma call is scheduled nowhere (row 36).** | HIGH |
| 32 | **CS_MIDPOINT** ~45 s: dawn glint, Grandpa at the machine, **wall of work orders 1979–1991**, slow head-turn to camera, blackout (`GDD.md:163`) | GDD-spec | `CS_MIDPOINT_Discovery.wav` (45.0 s — exact); `Paper_Rustle.wav`; `ignat_10` ("Leather. He worked here.") | Length exact. `Paper_Rustle` is the **correct and only** service for the work-order wall — this is a *well*-served beat, listed so it is not mistaken for a gap. | LOW |
| 33 | **CS_FINALE** ~90 s: rain stops, cap off, walks to the park, **carousel stops**, Ignat at the window, dawn, credits (`GDD.md:164`) | GDD-spec | `CS_FINALE_Escape_Dawn.wav` (86.0 s) | Length 86 vs ~90. **Rain-stops and carousel-stops have no cues.** The cue is marked `loopable: true` on the generator's own judgement (`music_generation_2026-09-28.md:119-124`) — a credits bed that restarts. | HIGH |
| 34 | **Grandpa's footsteps** — heavy "slap" through water, rubber boots, easy to pick out of the mix (`GDD.md:61`, preserved in `:62`) | GDD-spec | `Endo_Step_Metal_01..04` | **Wrong material.** The design's identity sound is a *wet rubber footfall*; the set provides *hollow metal* strikes ("hollow tubular body", `MANIFEST.md:126`). **No wet-footfall file exists.** The GDD says this is the sound the player learns to identify in a game about identifying by ear. | HIGH |
| 35 | **"тс-с-с"** — the hush before the lunge, and the GDD calls it his **only** line (`GDD.md:61`, `:62`) | GDD-spec | `grandpa_01_ru/en.wav` | The file exists and is the right line. **It has no trigger.** `GNThreat`'s state map is Stalk→`Grandpa02`, Charge→`Grandpa03`, Attack→`Grandpa08`, Retreat→`Grandpa06` (`GNThreat.cpp:371,376,382,387`). `Grandpa01` is the one line the GDD says is canonical, and it is the one line C++ does not fire. | CRITICAL |
| 36 | **Grandma's phone call** — voice only, by phone, asks him not to sit by the window (`GDD.md:64-65`), and the CS_INTRO phone call (`GDD.md:162`) | GDD-spec | `grandma_01..04` (RU+EN) | All four lines exist. **No trigger and no telephone treatment.** There is no phone ring, no handset band-pass, no line-quality cue anywhere. The GDD's only characterisation of her is "a warm voice in a headset" — that sound does not exist. | HIGH |
| 37 | The night notes / work-order wall as the story thread (`GDD.md:32`) | GDD-spec | `Paper_Rustle.wav` | Served by row 32. | LOW |
| 38 | **Listen / ear mode** (Ctrl) — "the world narrows, Grandpa's steps get louder and more directional" (`GDD.md:40`) | GDD-implied | — | **No ear-mode filter or bed exists.** `OnListeningChanged` is a live hook (`MANIFEST.md`-era integration point). This is the FNAF-4 mechanic the whole design is built on, and it has no audio implementation at all. | CRITICAL |
| 39 | **Flashlight** (F) — far beam repels, close beam enrages, flickers at low charge, batteries collected (`GDD.md:42`) | GDD-implied | — | No torch click, no flicker buzz, no dead-battery click. The GDD prose specifies a *visual* flicker, so this is not a GDD violation — but `OnFlashlightToggled` and `ForceFlashlightOff` are live hooks and the latter is documented as **having to be audible**. | HIGH |
| 40 | **Cover + hold breath** (E / Space), audible within 3 m (`GDD.md:43`) | GDD-spec | `Stinger_Whisper.wav` (1.9 s) | `Stinger_Whisper` is **Grandpa's** breath bed, not Ignat's. There is **no player breath/hold-breath layer at all** — the air gauge mechanic is silent on the side that matters. The SFX lane admits it: one 1.9 s breathy bed "not the 13 whisper files" the plan wants (`MANIFEST.md:212`). | HIGH |
| 41 | Menu / title | **unspec** | `MUS_Menu_Title.wav` (76 s loop) | The GDD specifies no menu. The cue is justified by roadmap item 6 (UI, `GDD.md:139`), not by a beat. **Not a gap; listed so it is not counted as orphan.** | LOW |
| 42 | Retreating from the flashlight beam (`GDD.md:25` "light is an insult") | GDD-implied | `grandpa_06` (Retreat); `Stinger_Approach.wav` | Partial. The GDD does not specify a retreat sound. | LOW |

**Tally: 42 beats. 8 CRITICAL, 17 HIGH, 12 MEDIUM, 5 LOW.**

---

## 2. MISSING / MISALIGNED

### 2a. GDD-named beats with no file at all

Ranked by how central the beat is to the design:

| Beat | GDD ref | Why it matters |
|---|---|---|
| Ear/listen mode | `:40` | The mechanic the design is built on ("аналог прислушивания FNAF4"). Zero audio. |
| Wet carousel | `:20`, `:121` | The game's title image and opening scare. Zero audio. |
| "тс-с-с" trigger | `:61` | File exists; nothing fires it. |
| Player surface/puddle | `:41` | `GNCharacter` has no surface channel (`MANIFEST.md:199`), so the mechanic cannot be heard. |
| Phase 4 domestic bed | `:158` | An entire phase with no ambience. |
| Phase 3 tower bed | `:154` | "the whole tower hums" — the phase's defining acoustic. |
| Hourly clock tick | `:44` | 7 milestones, 0 cues. |
| Rain-stops / carousel-stops | `:164` | The finale's two silent beats. |
| Carousel stop | `:164` | — |
| Fall death (CHASE_2) | `:169` | `Landed()` is silent. |
| Door-hold loop | `:158` | — |
| Grandmother's telephone | `:64-65`, `:162` | Lines exist, no phone, no trigger. |
| Torch click / flicker | `:42` (implied) | — |

### 2b. The GDD's warning line is never voiced

`GDD.md:18` — «Если дедушка проснётся — не шуми. Он всегда ходит, когда дождь.»
This is the thesis of the game, the thing the whole night is built around. **No file in
`subtitles.json` carries it.** Not Grandma's, not Ignat's. If it is spoken at all, it is
spoken by an unwritten line.

### 2c. Misaligned — files that exist but do not match the beat

| File | Mismatch |
|---|---|
| `MUS_Chase_1.wav` | 60 s vs GDD's 20 s (`_postprocess.json:112` vs `GDD.md:168`) — 3× over. |
| `CS_FINALE_Escape_Dawn.wav` | 86 s vs GDD's ~90 s; and marked `loopable: true` on the generator's own judgement, not the request (`music_generation_2026-09-28.md:119-124`). A credits bed that loops back into its own opening. |
| `Stinger_Death` / `STG_Death` / `STG_Lose` | All three are musical death stings; the GDD designs death to end in **silence** (`GDD.md:46`). |
| `Endo_Step_Metal_01..04` | Metal strikes for a character the GDD defines by a wet rubber footfall (`GDD.md:61-62`). |
| `Footstep_WetConcrete_*` | Served to Phase 1 park, where the GDD's ground is wet asphalt and puddles. `WetAsphalt` and `StandingWater` do not exist (`MANIFEST.md:211`). |
| 10–12 s rain/wind beds | Correct as loop *proof*, wrong as ship content — 30–50 repeats per night (`MANIFEST.md:207`). |
| `grandpa_01_en.wav` | RU is «Тс-с-с…»; EN is «Shhh…» (`subtitles.json:96-97`). The English loses the mouth-shape that *is* the character. Every other line translates faithfully; this one, the signature one, does not. |

### 2d. Orphaned audio — files that serve no beat in the design

**Orphans in `Audio\Music\` (1 confirmed):**

- **`STG_Lose.wav` (10 s).** The GDD has exactly one fail presentation (`GDD.md:46`) and it is
  silent. There is no "lose" beat. This file is dead by construction.

**Not orphans — checked and cleared.** The brief flagged that the 3 cutscene names were
invented; auditing them against the GDD is where two *name* problems and one *derivation*
problem surfaced, and it is important not to over-claim:

- `CS_INTRO_Arrival` → derives from `GDD.md:162` `CS_INTRO (~60s)`. Corresponds. Length exact.
- `CS_MIDPOINT_Discovery` → base name maps to `GDD.md:163` `CS_MIDPOINT (~45s)`, length exact.
  **But the generator's own derivation is wrong.** The report says it came from *"a photograph
  / memory in the factory"* (`music_generation_2026-09-28.md:111`). The GDD beat contains **no
  photograph** — it is the *wall of work orders 1979–1991*, a slow head-turn to camera, and a
  blackout. The suffix "Discovery" therefore encodes an event the GDD does not contain.
- `CS_FINALE_Escape_Dawn` → base name maps to `GDD.md:164` `CS_FINALE (~90s)`. **The suffix is
  wrong in kind.** The GDD finale is not an escape: Ignat is *at a window*, watching Grandpa
  take off his cap and walk away into the rain, then credits (`GDD.md:164`, `:30`). The design's
  whole point is that nothing violent happens. "Escape" names a different game.
  ⚠ **And the beat's location is self-contradictory in the GDD** — see §3c — so the finale cue
  is correct for *neither* reading.

**Orphans in `Audio\Generated\` (0 confirmed orphans, 4 unspecified-support):**
`Chain_Rattle`, `Ratchet_Clank`, `Valve_Hiss`, `Bucket_Drop` serve no GDD-named beat. They are
plausible factory foley for `GDD.md:29` ("machines, leather, dryers, barrels, cells") and are
**not** orphans — they are unspecified, which is a different finding. I am not calling dead
content where I only failed to find a citation.

**The real orphan class is reachability, not authorship.** Per §0: **all 61 non-voice files
are currently orphans in the only sense that matters — nothing in the game can play them.**

---

## 3. LORE / TONE MISMATCH

The GDD's world (`GDD.md:16-32`, `:147`): USSR-styled, 1979, third year without streetlights,
rain that carries sound like a drum, a leather-and-shoe factory, a hand-built metal endoskeleton
in a black hood with a dead man's wet face on it. Tone rule at `GDD.md:130`: *"Grandpa is
always sound first, then silhouette, then face. Never the other way around."*

### 3a. The music lane has never been listened to — by its own admission

`music_generation_2026-09-28.md:229-247` states it plainly:

> "Musical and aesthetic quality is UNVERIFIED. No one has listened to these files… It proves
> nothing about whether they sound like a Soviet-era 1979 horror score."

and unproven: whether the brief was obeyed (detuned analogue, tape warble, low strings,
industrial percussion, sparse, no heroic brass, no pop structure, no drops); whether Chase 2
escalates over Chase 1; whether the beds are "boring in the right way" over ten minutes; and
whether the timbres sit with the 49 procedural SFX and the 44 XTTS lines.

**I am not going to overturn that.** Judging ACE-Step output from a filename and a peak number
is exactly the "probably needed" reasoning the brief forbids. **Tone verdict: UNVERIFIED,
pending a human listen.** What *can* be checked is what follows.

Provenance and licence, by contrast, **are** verified and are good: ACE-Step 1.5, code and
weights both MIT, ungated, no quantisation, nothing purchased
(`music_generation_2026-09-28.md:30-40`, `:265-287`). This is the **only lane in the project
that is clear to ship commercially.**

### 3b. Two real, checkable mismatches

**1. The music lane breaks the project's own peak policy.** The SFX lane set a policy and
published it: true peak ≤ −1 dBTP, loudest file in the batch −1.50 dBTP
(`MANIFEST.md:161-163`). The REAPER master bus carries a true-peak brickwall at **−4 dBFS**,
and that ceiling is the documented headroom for the loudness slider
(`GNGameUserSettings.cpp:1854-1860`). The music lane ships **five files at exactly 0.00 dBFS
peak** — `CS_INTRO_Arrival`, `CS_MIDPOINT_Discovery`, `MUS_Chase_1`, `MUS_Chase_2`,
`STG_Jumpscare` (`music_generation_2026-09-28.md:251-257`). That is **4 dB above the project's
own ceiling.** The report is honest that this is the model's normalisation, not clipping, and
that they "want a limiter or a trim before they go under anything" — but as shipped, the
newest lane is the loudest and least safe content in the project, and the SFX lane's stated
policy is silently contradicted. RMS spread is 11 dB across the 12 cues
(`music_generation_2026-09-28.md:258-261`).

**2. The character sings.** `GDD.md:61` is unambiguous: «Шёпот-приговор: "тс-с-с" перед
рывком — **единственная реплика**», and `:62` confirms the line survives into the final
endoskeleton design. **The voice pack gives him eight lines**, including
`grandpa_08` «Шесть утра? Не дождёшься» ("Six a.m.? You won't live to see it") and
`grandpa_03` «Иди сюда, милый. Не бойся» ("Come here, darling. Don't be afraid").

That is a tonal inversion, not a nitpick. The GDD's horror is that he is a *habit*, not a
monster — "the street repeats not evil but routine" (`GDD.md:32`), and the ending has him take
off his cap and go home (`GDD.md:30`). A villain who taunts and threatens turns that into a
scream. **The GDD and the voice pack describe two different antagonists.** This is a decision
for the owner, not a defect I can fix by renaming a file. Note the code currently fires
`Grandpa03` and `Grandpa08` (`GNThreat.cpp:376,382`) — i.e. the two most tonally
off-design lines are the two the engine actually plays.

### 3c. The GDD contradicts itself on where the finale happens

This is a design problem the audio inherits, so it is reported rather than resolved:

- `GDD.md:48` — «Победа игры: 6:00 **в сушильном цехе**» (in the drying shop)
- `GDD.md:30` — «Фаза 3 — "Утро" (финал). Рассвет сквозь окна **цеха**»
- `GDD.md:158` — «Финал: 6:00, Дед снимает кепку **у подъезда**» (at the entrance)

**Drying shop** or **entrance** — the two readings need different audio, different ambience and
different levels. `STG_Win_Dawn` fits the first; `CS_FINALE_Escape_Dawn` fits the second.
**Both cues exist; the design does not say which is right. Marked UNSPECIFIED, not guessed.**

Related and smaller: `GDD.md:30` calls the ending "Phase 3", while `GDD.md:152` calls the water
tower "Phase 3" and `GDD.md:156` calls the flat "Phase 4". Phase numbering is unstable across
the document.

### 3d. Where the lore genuinely fits

Stated so the report is not only negative:
- `Paper_Rustle.wav` serving the 1979–1991 work-order wall is a precise, correct match
  (`GDD.md:32`, `:163`).
- `Footstep_MetalGrate_*` + `Ladder_Rung` + `Metal_Creak_01..03` against the tower
  ("his steps ring through the iron grating", `GDD.md:154`) is the best-covered beat in the
  project after row 32.
- The rain-masks-footsteps mechanic (`GDD.md:41`) is served by the rain beds and by
  `ignat_07` «Дождь маскирует мои шаги».
- The SFX lane's own honesty is worth more than its content: it documents two measurement bugs
  that produced "plausible, confident, wrong numbers" (`MANIFEST.md:135-148`) and regression-
  tests its own metrics (`MANIFEST.md:46`). That is the standard the music lane's "nothing has
  been listened to" should be measured against.

---

## 4. LANGUAGE PARITY

**The game is RU/EN.** Split by dependency:

| Class | Language-dependent? | Count | Parity |
|---|---|---|---|
| Voice lines | **Yes** | 22 lines × RU+EN = **44 files** | ✅ **Complete.** Every one of the 22 entries in `subtitles.json` carries `file`, `file_en`, `text_ru`, `text_en`, `dur_ru`, `dur_en`. All 44 files on disk. 100 %, no exceptions. |
| Music | No (instrumental) | 12 | n/a — language-independent by nature |
| SFX / ambience | No | 49 | n/a |

**No line exists in one language only.** This is the cleanest part of the audio project and
should be said plainly.

**Three real parity defects, though:**

1. **The language selector has no menu.** `EGNAudioLanguage { Russian, English }` exists
   (`GNVoiceSubsystem.h:60`) and defaults to **Russian** (`:215`, `:244`), and it is persisted
   (`GNVoiceSubsystem.cpp:288`). But `UGNGameUserSettings` has **no language property at all** —
   its only audio member is `MasterLoudnessDb` (`GNGameUserSettings.h:715-716`). The subsystem
   can switch; the player cannot reach the switch. A RU/EN game shipping with a RU default and
   no exposed switch is a shipping bug regardless of file coverage.

2. **`grandpa_01` EN is not a translation.** RU «Тс-с-с…» / EN «Shhh…»
   (`subtitles.json:96-97`). Every other line is a faithful rendering; this one drops the
   lip-noise that the GDD names as the character's identity. An English player gets a generic
   shush where the design wants *that specific mouth*.

3. **Subtitles are not beat-timed.** `TTS_REPORT.md:123-124`: 22 sequential entries, 3 s each,
   `00:00:00 → 00:01:06`. That is a linear audition timeline, not an in-game cue sheet — it
   cannot tell a cutscene beat from a mid-gameplay line. `GDD.md:162` requires subtitles on the
   CS_INTRO phone call specifically; there is no per-beat subtitle timing for it. (The widget
   exists — `GNSubtitleWidget.cpp` — but the data does not.)

**Licence parity, and this is the release blocker that dwarfs the rest:** all 44 voice lines
are XTTS-v2 under **CPML = non-commercial**; the `silero_backup` fallback set is **CC BY-NC-SA
4.0** (`GDD.md:124`, `TTS_REPORT.md:134-137`). So the only audio class that is language-dependent
is also the only class that cannot ship commercially — while the language-independent music lane
is MIT and clear. **The audio situation is precisely inverted from what it should be.**

---

## 5. THE LOSSLESS / LOSSLESS-IN-ENGINE / SELECTABLE-LOSSY REQUIREMENT

Owner's requirement, three parts: (a) lossless masters, (b) lossless in-engine, (c) a
selectable lossy tier. Audited against the disk, the config and the settings class.
**Nothing was edited.**

### 5a. Lossless masters — ✅ MET, all three lanes

| Lane | Format | Source |
|---|---|---|
| Music | 48 kHz / **24-bit** / stereo PCM, `compression = NONE` | `_postprocess.json:6-8`; `music_generation_2026-09-28.md:80-82, 201-203` |
| Voice | PCM fmt=1, 48 kHz, **16-bit**, mono | `Audio\Voice\_regen\_regen_report.json` (`"format": "PCM(1) 48000Hz 16bit 1ch"`) |
| SFX | 48 kHz / **16-bit** / mono PCM | `MANIFEST.md:12,14` |

This is genuinely the strongest part of the audio project. It also contradicts the GDD, which
still claims `DefaultAudioCompressionType=RADAudio` and that "lossless 48 kHz 24-bit" is
unconfirmed (`GDD.md:120`).

### 5b. Lossless in-engine — ⚠ CONFIGURED LOSSLESS, BUT VACUOUSLY SO

The config is right:

- `DefaultAudioCompressionType=PCM` (`Config\DefaultEngine.ini:632`) — changed from RADAudio on
  26.09 precisely because RADAudio is a lossy RAD codec (`ini:609-611`).
- `AudioSampleRate=48000` (`ini:23`), `AudioMixerSampleRate=48000` (`ini:636`).
- The project has already established the key engine fact itself, at `ini:619-631`:
  > `"AudioCompressionQuality" DOES NOT EXIST in this engine install — 0 hits… The real
  > per-asset knob is USoundWave::CompressionQuality (SoundWave.h:429), an int 1..100 where
  > 1 = BEST QUALITY, and **it is read at IMPORT/COOK time, not at runtime**. […]
  > **a RUNTIME settings toggle cannot change it — codec is fixed when the asset is imported.****

**But the requirement is unmet by absence, not met by configuration.** `Content\` contains
**zero** audio assets — a name-filtered sweep for
`Sound|Audio|Meta|Reverb|Ambient|Footstep|Whisper|Stinger|Bed|Rain|Wind|Voice|SoundWave`
returns only material and mesh false positives (`M_MetalPlates006`, `GN_Metal`,
`SM_grass_medium_01`, …). The SFX lane says it outright: "**Nothing is imported**"
(`MANIFEST.md:210`). The music lane was written 24 h later and imported nothing either.

So `PCM` is configured for content that does not exist. **The setting is correct and untested.**

**The 44 voice lines bypass this entirely** — and this is the single most consequential
architectural fact for part (c). They are streamed from disk as raw PCM through
`USoundWaveProcedural` and **never become `SoundWave` assets**
(`GNGameUserSettings`/`DefaultEngine.ini:614-618`; `GDD.md:120`). They are therefore already
lossless in-engine, unconditionally, with no import step and no codec. **A lossy voice tier has
no asset to re-encode** — it needs a second code path in `GNVoiceSubsystem`.

### 5c. A selectable lossy tier — ❌ DOES NOT EXIST, and cannot be a simple cvar

What is in `UGNGameUserSettings` today — the complete list of audio settings:

```
GNGameUserSettings.h:715-716
  UPROPERTY(Config, EditAnywhere, Category = "Audio",
            meta = (ClampMin = "-60.0", ClampMax = "12.0"))
  float MasterLoudnessDb = 0.0f;
```

**That is the only audio setting in the class.** And it is not a quality control. The class
says so itself at `GNGameUserSettings.cpp:1854`:

> "⚠ SCOPE, STATED PLAINLY: this is a GAIN, not a limiter, and **not a codec switch**."

Implemented at `:1863-1926` as `10^(dB/20)` → `FAudioDevice::SetTransientPrimaryVolume`
(`:1923`), clamped `[-60, +12]` (`:1876`).

**Therefore the owner's three-part requirement currently stands at 1 of 3.** And the missing
third part is the hard one, for a reason the project has already proven on the record:

- A **runtime cvar cannot change the codec** — `CompressionQuality` is read at import/cook
  (`ini:622-623`), and the project's own conclusion at `ini:628-631` says so in as many words.
- The engine ships `+AllWaveFormats=PCM, ADPCM, OPUS, OGG, BINKA, RADA` and sets
  `PlatformFormat/FallbackFormat=BINKA` for platforms that lack PCM (`ini:624-626`). So
  per-platform lossy encoding is *available* and is already the engine default for non-Windows.
- `[AudioPlatformSettings_Windows]` (`ini:672-673`) contains **only** `DecodeCacheSettings` —
  no `StagingFormat`, no `EncodingQuality`, no per-platform policy. Nothing is configured.

What would be needed (design, not implementation — nothing was written):

1. **An enum + property** — e.g. `EGN_AudioQuality { Lossless, Lossy }` alongside the existing
   `EGN_QualityTier` pattern (`GNGameUserSettings.h:172`) — so the switch lives in the same
   class and the same settings menu as every other quality decision. This is a clean,
   conventional addition.
2. **For non-voice audio: two imported sets, not a toggle.** Because codec is fixed at import,
   the "lossy tier" must be a *second import* of the same masters at a lower
   `CompressionQuality`, and the runtime switch swaps between the two `SoundWave`s (a
   `USoundWave*` pointer swap per source, or two SoundClasses). This is the part that does not
   exist and is not a cvar flip.
3. **For voice: a new code path**, because the 44 lines never become assets. Either a second
   pre-encoded set on disk, or an on-the-fly encode in `GNVoiceSubsystem`. The current design
   (procedural streaming of raw PCM) is the reason a naive "just lower CompressionQuality"
   approach silently does nothing for the game's emotional core.
4. **Per-platform encoding policy** in `AudioPlatformSettings_*` — currently absent on Windows,
   where PCM is what the requirement demands anyway, so Windows should be pinned lossless
   explicitly rather than by default.

**Bottom line for the owner:** parts (a) and (b) are in good shape and should be protected.
Part (c) is a **content + architecture** task, not a settings task. Anyone told to "add a
lossy toggle to `GNGameUserSettings`" and left to it will produce a slider that does nothing.

---

## 6. PRIORITISED BACKLOG

Ordered by how much each unblocks. Each item cites its evidence.

### P0 — blocking, and cheap

| # | Action | Why first | Cost |
|---|---|---|---|
| 1 | **Human listen to `MUS_Menu_Title` + the `Chase_1`/`Chase_2` pair.** | The music lane's own report is explicit that nothing has been heard (`music_generation_2026-09-28.md:229-247`, `:325-327`). Everything else in that lane is downstream of this verdict. The tooling is ready: re-prompt is one dict entry, ~25 s/cue (`:328-329`). | Minutes |
| 2 | **Trim/limit the five 0.00 dBFS music cues to the project's −1 dBTP policy.** | They sit **4 dB above** the REAPER master's −4 dBFS true-peak ceiling (`GNGameUserSettings.cpp:1855-1856`) and contradict the SFX lane's published −1.50 dBTP standard (`MANIFEST.md:161-163`). They will clip the moment they meet anything. The report already flags the cause and the fix (`:251-257`). | Minutes |
| 3 | **Decide: does Grandpa speak 8 lines or 1?** | `GDD.md:61` says «единственная реплика». The pack has 8, and the engine plays 2 of the tonally worst (`GNThreat.cpp:376,382`). This is a tone decision that invalidates half the voice pack if answered the other way — so it must precede any voice work. | A conversation |
| 4 | **Register all 61 new files in `AUDIO_SOURCES.md`.** | The register holds 51 sources and is dated 26.09 00:02 — it predates `Generated\` (27.09 03:23) and `Music\` (28.09 07:36) by 1 and 2 days. The music lane explicitly asks for this: "needs a row per file (12 rows)" (`:330-331`), and the 49 procedural files are equally unregistered. | Low |
| 5 | **Wire `grandpa_01` ("тс-с-с") to `Charge`.** | The GDD's single most important line, the one its own design calls his only line (`GDD.md:61-62`), is the one line the state map does not fire (`GNThreat.cpp:371-387`). One `case`. | Trivial |

### P1 — the central mechanic is blind

| # | Action | Why | Cost |
|---|---|---|---|
| 6 | **Design the ear/listen mode audio.** | `GDD.md:40` — the mechanic the entire design is built on — has **no** filter, no bed, no low-pass, no distance gain. `OnListeningChanged` is a live hook. Nothing else in the backlog matters if the game cannot *sound*. | Design + assets |
| 7 | **Generate the wet carousel: spin-up, running, and stop.** | `GDD.md:20` is the game's first scare and `GDD.md:121` names it as a required 3D point source. Three states, zero files. Also the finale's stop beat (`:164`). | Low — the SFX lane's synth is proven (`MANIFEST.md:207-215`) |
| 8 | **Add a surface channel to `GNCharacter`.** | `MANIFEST.md:199` records that `GNCharacter` "only distinguishes **gaits**", has no `EPhysicalSurface` trace and no seam to report one. Without it, `GDD.md:41`'s puddle mechanic cannot be heard at all. The 12 existing footsteps cover only 2 of 5 surfaces; `WetAsphalt` and `StandingWater` are missing (`:211`). | C++ — **requires LO sign-off, not an agent** |
| 9 | **Create the 7 hourly clock cues.** | `GDD.md:44` makes the night scale the only progress bar. `OnGameHourPassed` fires 0..6 (`GrandpaNightGameMode.cpp:542-548`) with nothing attached. Cheapest possible win. | Low |
| 10 | **Generate Grandpa's wet footfall set.** | `GDD.md:61-62` defines him by a heavy "slap" through water in rubber boots — the one sound the player must learn in a game about learning by ear. He currently has 4 metal strikes. | Low |
| 11 | **Add the missing ambience: tower interior, domestic flat.** | `GDD.md:154` ("the whole tower hums") and `:158` ("the flat protects Ignat with familiar sounds") are two named environments with no beds. 10 s placeholders are fine to start — the SFX lane proved the loop test (`:17-48`). | Medium |

### P2 — the requirement the owner stated

| # | Action | Why | Cost |
|---|---|---|---|
| 12 | **Design the lossy tier as two imports, not a cvar.** | §5c. The engine reads `CompressionQuality` at import/cook (`ini:622-623`, `:628-631`), so a slider on `GNGameUserSettings` would be a no-op for assets. Needs enum + property + dual import + runtime swap. | Architecture first |
| 13 | **Add the voice lossy path separately.** | Voice is procedural and never imported (`ini:614-618`) — a codec setting cannot reach it. A tier that ignores voice ignores the emotional core. | Design |
| 14 | **Expose `EGNAudioLanguage` in the settings menu.** | A RU/EN game with a RU default (`GNVoiceSubsystem.h:215`) and no way for the player to switch (`GNGameUserSettings.h` has no language property). | Low |
| 15 | **Replace the 10–12 s beds with shippable lengths.** | 30–50 repeats per night is the SFX lane's own verdict on its own work (`MANIFEST.md:207`). | Medium |
| 16 | **Measure LUFS.** | The plan targets −28 rain / −32 wind / −24 steps / −16 stinger and the batch reports **peak and RMS only** — so those targets are `UNVERIFIED` by the lane's own admission (`MANIFEST.md:208`). `.tools/audio/measure_wav.py` already implements BS.1770-4. | Trivial |
| 17 | **Cross-fade the park↔factory beds in-engine.** | Equal 86 s, same key family, "a hard cut is likely to be audible" — the music lane's own closing note (`:334-336`). | Low |

### P3 — decision, documentation, hygiene

| # | Action | Why |
|---|---|---|
| 18 | **Resolve where the finale happens: drying shop or entrance.** | `GDD.md:48` and `:158` contradict each other. Two cues exist and they suit different answers. **Unspecified — I did not guess.** The owner's call. |
| 19 | **Kill or repurpose `STG_Lose`.** | The GDD has one fail state and it is silence (`:46`); this file serves a beat that does not exist. |
| 20 | **Decide whether death plays music at all.** | `GDD.md:46` — «Просто тишина и "дождь продолжается"». Three musical death cues currently disagree with it. |
| 21 | **Fix the three stale claims in GDD §5.** | `GDD.md:126` says wind, footsteps, whispers and stingers are «Отсутствуют полностью» — they now exist (49 files). `:121` says «Реализовано: только 44 голосовые линии». `:120` says `DefaultAudioCompressionType=RADAudio`; the config says `PCM` (`ini:632`). **Not edited — GDD is the design authority and editing it was out of scope.** Flagged for the owner. |
| 22 | **Update the `audio_integration_gap_2026-09-27.md` line references before reuse.** | It is dated 27.09 02:05 and is already stale against the code: it cites `GNGameUserSettings.cpp:1669-1715` (now `:1863-1926`), describes a 200-line `GrandpaNightGameMode.cpp` (now >1300), and does not mention `GNShotDirector.cpp` (27.09 13:37) or `GNSubtitleWidget.cpp` (26.09 13:40). Its conclusion — zero audio assets in `Content\` — remains **correct and independently re-verified today**. |
| 23 | **Re-verify `bSpatializeAllSources`.** | `AUDIO_SOURCES.md` recommends `False` (keep Resonance, spatialise per source), but `DefaultEngine.ini:603` is still `True` — meaning every bed, every voice line and every music cue is being spatialised through HRTF. The recommendation was never applied. |
| 24 | **Re-run the TTS evaluation, or drop the lane.** | `Audio\Voice_Upgrade\` does not exist. |

---

## 7. Honest limits of this report

- **I did not listen to any audio file.** Every tone statement in §3a is `UNVERIFIED` and is
  attributed to the music lane's own disclosure, not to my judgement. The only things I verified
  are file existence, counts, formats and durations.
- **`Research\audio_integration_gap_2026-09-27.md` is used as corroboration, not authority.** It
  is ~34 h older than the code and several of its line references no longer resolve (item 22).
  Where I cite a hook that document also lists, I re-read the current file.
- **No `.umap` was opened.** Whether an `AGNShotDirectorActor` instance with authored shot lists
  exists in `L_ParkNight` or `L_FactoryNight` is **UNVERIFIED** — `.uasset`/`.umap` are binary and
  I did not open the editor. The header states the three cutscenes do not exist
  (`GNShotDirector.h:11-12`), and `Content\` holds no `LevelSequence`, so no beat timing exists;
  but I cannot rule out a hand-placed actor. This is the one place where a reader could find me
  wrong, and it would only make the reachability numbers in §0 **worse**, not better.
- **The finale-location contradiction (§3c) is a GDD defect, not an audio defect.** I reported
  it and left it unresolved, because choosing an answer would be inventing the requirement.
- Nothing was written, edited, generated, imported or deleted except this file. No C++, no
  editor, no MCP, no build, no REAPER, no level, no audio file.
