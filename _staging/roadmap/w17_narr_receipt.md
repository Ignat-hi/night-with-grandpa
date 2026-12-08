# W17 — narrative source lane (G-5) receipt

Lane: w17-narr, 2026-12-08. Owner ruling #7: build G-5 — `docs_4_spec.md:60` found no
note/collectible code or asset refs anywhere; a source search for `1979|JobSlip|WorkNote`
returned comments only. Deliverables (a) note/collectible + RU/EN text table + collection
tracking + placement data (data only, no Content writes), (b) a grandma phone-call trigger
map binding existing voice-line ids to narrative beats with missing lines listed as GAPs,
(c) tests + sabotage recipes.

**Scope discipline, measured:** NO build, NO editor, NO `Content/` writes, no git ops, no
`Config/` edits. Every command in this receipt was bounded and run this session. The four
edited files are the only modified paths in this lane's ownership
(`git status --short` on the owned paths shows `M` on `GNCharacter.{h,cpp}` and
`GNVoiceSubsystem.{h,cpp}`, and `??` on `Source/GrandpaNight/Narrative/` and
`Source/GrandpaNight/Tests/GNNarrativeTests.cpp` — nothing else).

---

## 1. What was built — deliverable (a), the notes

### 1.1 New files (10, all under `Source/GrandpaNight/Narrative/`)

| File | Lines | Role |
|---|---|---|
| `GNNoteTable.h` | 138 | `FGNNoteRow` (id, level, anchor, location, RU/EN title+body, source, `bGddQuote`) + the static data API. Header documents the text-provenance rule. |
| `GNNoteTable.cpp` | 199 | The 7-row table (`GNNotePrivate::GNoteTable` at `:17`), search by value (`FindRow` at `:113`), per-level counts, RU/EN getters. |
| `GNNoteSubsystem.h` | 83 | `UGNNoteSubsystem : UWorldSubsystem` — collected-set lifetime argument (no save game exists; one night = one world). |
| `GNNoteSubsystem.cpp` | 81 | `MarkCollected` (unknown id refused, warned once), `IsCollected`, per-level counts, `ResetCollected`, `OnNoteCollected`. |
| `GNNoteActor.h` | 107 | `AGNNoteActor` — `USphereComponent` `InteractBounds` (QueryOnly, WorldDynamic, overlaps `Pawn`), `NoteId`, `InteractRadiusCm=300`, `ReadNote`, `GetPromptText`, `OnNoteRead` (BlueprintImplementableEvent). |
| `GNNoteActor.cpp` | 149 | Overlap begin/end → `RegisterNoteActor` / `UnregisterNoteActor` on the pawn; `ReadNote` finds the row, marks collected, broadcasts, logs; language resolved from `UGNVoiceSubsystem::GetLanguage` with RU fallback. |
| `GNPhoneCallMap.h` | 129 | `FGNPhoneBeatRow` (beat, log name, line id, level, `AtSeconds`, zone centre/radius, source citation) + the static map API. |
| `GNPhoneCallMap.cpp` | 134 | The 4-row table (`GPhoneTable` at `:28`), and `ShouldFirePhoneBeat` = `UGNAudioPlayMap::ShouldFireLevelCue` (the project's one clock/cutscene gate) plus the zone term. |
| `GNPhoneCallSubsystem.h` | 95 | `UGNPhoneCallSubsystem : UTickableWorldSubsystem` — the driver the map never had. |
| `GNPhoneCallSubsystem.cpp` | 187 | Tick gathers the world's facts (clock, level, cutscene state, pawn) and calls `EvaluateBeats`, which owns every rule; latch-on-failure vs retryable deferral. |

### 1.2 Edited products (4)

| File | Change |
|---|---|
| `Source/GrandpaNight/Character/GNCharacter.h` | `InteractAction` UPROPERTY + `static FKey GetInteractKey()` (decl `:225`), `RegisterNoteActor`/`UnregisterNoteActor` (`:905-906`), `TryInteract()` (`:918`), `HandleInteract` (`:1377`), `GetNearestNoteInRange` (`:1382`), `NoteActorsInRange` (`:1564` — all three re-pointed 2026-12-08 in §7.3a). Key-choice doc block on the UPROPERTY (measured evidence repeated below). |
| `Source/GrandpaNight/Character/GNCharacter.cpp` | `MakeAction("GNIA_Interact")` (`:244`), `IMC->MapKey(InteractAction, GetInteractKey())` (`:329`), `GetInteractKey()` returns `EKeys::R` (`:349`), legend row (`:425`), `BindAction(..., Started, ...)` (`:1015`), `HandleInteract`/`TryInteract`/`GetNearestNoteInRange` (`:1076-1125`), register/unregister (`:2091-2105`). Also corrected the now-false crouch rationale at `:113-121` (it still claimed `E` / `GNIA_Interact` was "reserved but unbuilt"). |
| `Source/GrandpaNight/GNVoiceSubsystem.h` | `EGNPhoneBeat` enum (None/IntroShift/IntroNotByWindow/IntroGoodnight/FinaleCallback/Count) at `:90` + `static_assert` (`:99`); `PlayPhoneCallBeat(EGNPhoneBeat)` decl at `:187`. |
| `Source/GrandpaNight/GNVoiceSubsystem.cpp` | `PlayPhoneCallBeat` implementation at `:683`: unknown/None beat refused; a second line is refused while `GetActiveLineId() != None` (logged `DEFERRED reason=line-active`). This is the one rule added over `PlayVoiceLine`, whose replace behaviour is correct for cutscenes and wrong for a phone call. |

### 1.3 The note table — 7 notes

| Id | Level | Anchor (measured) | Location | Source |
|---|---|---|---|---|
| `factory_workorder_1979` | `L_FactoryNight` | `SM_Machine_1` at (0,-3000,150), bounds x±200 y -3100..-2900 z 0..300 | (0,-2880,220) | GDD.md:81 (quoted) |
| `factory_workorder_1983` | `L_FactoryNight` | `SM_Machine_4` at (0,2500,150), y 2400..2600 | (0,2380,220) | GDD.md:81 (quoted) |
| `factory_workorder_1987` | `L_FactoryNight` | `SM_Shelf_NW` at (-5000,-5000,300), x -5400..-4600, y -5100..-4900, z 0..600 | (-4580,-5000,300) | GDD.md:81 (quoted) |
| `factory_workorder_1991` | `L_FactoryNight` | `SM_Barrel_1` at (-3182,3182,100), top z=200 | (-3182,3182,210) | authored from GDD.md:81's 1979–1991 range |
| `tower_workorder_rounds` | `L_TowerNight` | Z4 deck top z=1721.01 / floor z=1600.01; tank X -348..348, Y -352.58..348; shaft ±500 | (-430,0,1620) | GDD.md:226 + `level_tower_spec_2026-09-27.md:94` (Z4 tank ring) |
| `home_workorder_stack` | `L_HomeDawn` | H1; `SM_Home_Chest` x 18.5..113.9, y 197..247.9, z 0..49.4 (spec's "shelf" has no mesh — substitution stated in the row comment) | (66,222,55) | `LEVELS_TOWER_HOMEDAWN_SPEC.md` §3.2 H1 + GDD.md:81 |
| `home_pharmacy_memo` | `L_HomeDawn` | H5; `SM_Home_Bed` x 700..900.4, y 240..380.4, z 0..76.2 (no dresser mesh — substitution stated) | (800,310,82) | `LEVELS_TOWER_HOMEDAWN_SPEC.md` §3.2 H5 + GDD.md:113 |

Counts: factory 4, tower 1, home 2, park **0 by design** — GDD.md:81 puts the work orders in
the factory, and the park has no authored paper prop.

Provenance honesty: the three `bGddQuote` rows carry GDD.md:81's own phrases verbatim
(«проверил карусели, всё чисто», «грипп, в цех не пошёл», «внук родился, карусели починил»
— re-read this session at `GDD.md:81`); the other four are authored from the same braid and
say so in their `Source` field. No other asset or line text was invented.

### 1.4 Read/collect path

`R` → `AGNCharacter::HandleInteract` → `TryInteract` (dead-refusal, nearest registered note
inside `InteractRadiusCm`, 2-D distance) → `AGNNoteActor::ReadNote` → `FindNote` → first read
`UGNNoteSubsystem::MarkCollected` → `OnNoteRead(Title, Body, bFirstTime)` + log
`[GNLog] note read id=… level=… first=… title='…' chars=…`. A re-read shows the text and does
not count twice; an unknown id refuses and does not count. Prompt text is built from
`GetInteractKey().GetDisplayName()`, so the sentence a player reads and the key the pawn
listens for cannot drift apart.

### 1.4a Storage placement — why the in-range list lives in the character, not the subsystem

The split is by KIND of fact, and it is the pattern the hide volumes already established:

- **`UGNNoteSubsystem` owns collection** — a per-world fact ("this paper has been read") that
  must survive a pawn respawn within a night. That is why it is a world subsystem.
- **`AGNCharacter::NoteActorsInRange` owns proximity** — `TArray<TWeakObjectPtr<AGNNoteActor>>`
  (`GNCharacter.h:1564` — was `:1558` before §7.3 added 6 lines above it), rebuilt by overlap events (`GNNoteActor.cpp:73` registers,
  `:82` unregisters) and read by `GetNearestNoteInRange` on the key press. Proximity is a
  property of ONE pawn and is meaningless to any other; putting it in the world subsystem
  would make a second pawn's range list the first pawn's problem. It is also exactly
  `HideVolumesInRange`'s existing contract (`GNCharacter.cpp`), so the character has one
  pattern for "what is in reach" and the subsystem one for "what has happened".
- Weak pointers, because a note destroyed while in range must not keep a slot;
  `UnregisterNoteActor` additionally prunes every stale entry at the only moment the list
  changes (same contract as `UnregisterHideVolume`).

**Call-site agreement, re-verified after an ownership extension was granted:** the two call
sites (`GNNoteActor.cpp:73` `Character->RegisterNoteActor(this)`, `:82`
`Character->UnregisterNoteActor(this)`) pass an `AGNNoteActor*`, which is exactly the declared
parameter type — `void RegisterNoteActor(AGNNoteActor* Note);` / `void UnregisterNoteActor(
AGNNoteActor* Note);` (`GNCharacter.h:905-906`), defined at `GNCharacter.cpp:2091-2105`. The
typed parameter (rather than the suggested `AActor*`) keeps the contract narrow and removes a
`Cast<AGNNoteActor>` from every entry of `GetNearestNoteInRange`. The forward declaration is
`GNCharacter.h:43`.

### 1.5 Placement is DATA, as briefed — the integration step owed by a level lane

The brief said placement data only, no Content writes. The table carries the authored
coordinates; **no actor is placed in any `.umap` by this lane, and no runtime spawner was
shipped on purpose** (a spawner would make the level lane's placed instances duplicate the
table's, and would move the placement owner from the level to code). The one line of
integration owed: place one `AGNNoteActor` per row at the row's `Location`, with `NoteId` set
to the row's id. Test 3 (`PlacementMatchesTheLevelGeometry`) already proves each coordinate
sits on the named, measured geometry, so the placement pass cannot silently drift.

---

## 2. What was built — deliverable (b), the phone-call map

### 2.1 The four calls (all lines exist on disk; no audio invented)

| Beat | Line | Level | At (s) | Zone | Source |
|---|---|---|---|---|---|
| `IntroShift` | `grandma_01` | `L_ParkNight` | 12.0 | none | GDD.md:225 + `SEQUENCER_BUILD_SPEC.md` INTRO.4 |
| `IntroNotByWindow` | `grandma_02` | `L_ParkNight` | 16.0 | none | GDD.md:114 + INTRO.4 |
| `IntroGoodnight` | `grandma_04` | `L_ParkNight` | 18.0 | none | GDD.md:114 + INTRO.5 (grandma_03 excluded — CS_03 owns it) |
| `FinaleCallback` | `ignat_09` | `L_HomeDawn` | 450.0 | (1360,-80) r=300 (H6 alcove) | `SEQUENCER_BUILD_SPEC.md` FINALE.6 + `LEVELS_TOWER_HOMEDAWN_SPEC.md` §3.2 H6 |

Cross-check against the project's own play map: `GNAudioPlayMap.cpp:184-193` already has
beat rows binding the same four cues to the same four lines (`GrandmaCallPickup`→Grandma01,
`GrandmaNotByWindow`→Grandma02, `GrandmaGoodnight`→Grandma04, `IgnatAnswersPhone`→Ignat09).
Those rows had **no caller** — `_staging/roadmap/design_voice_triggers.md` rows 19-22 and
row 9 record all four as UNWIRED "OWNER DECISION", and its §3 names "a phone beat at dawn on
L_HomeDawn" as an acceptable resolution for Ignat09. This map is that caller. The two tables
agree on every line; if the beat cues ever gain their own caller, `PlayPhoneCallBeat` should
dispatch through `FireBeat` and keep the refusal gate, and the duplicate line field becomes a
cross-check.

### 2.2 Timing is measured, not rounded to taste

Durations re-read this session from `Audio/Voice/subtitles.json`, gaps chosen as the tightest
whole second that lets the previous line finish in **both** languages:

`grandma_01` 3.351 RU / 3.119 EN → 12.0 (ends ≤15.35) · `grandma_02` 1.961 / 1.883 → 16.0
(ends ≤17.96) · `grandma_04` 1.757 / 1.811 → 18.0 (ends ≤19.76) · `ignat_09` 3.518 / 2.355 →
450.0 (the first second of the last half-minute of Home's 480 s night — 480 s since the
2026-12-08 P1-2 retune; the take ends by 453.52, before any CS_03 start).

### 2.3 The gate and the driver

- `UGNPhoneCallMap::ShouldFirePhoneBeat = bPlayerInZone && UGNAudioPlayMap::ShouldFireLevelCue(...)`
  — the clock floor and the cutscene veto are the project's existing predicate, not a second
  copy; this lane adds only the zone term.
- `UGNPhoneCallSubsystem::Tick` early-outs without a GameMode (editor/menu/test worlds),
  caches the persistent level name once, and only pays the cutscene iteration on frames where
  a row's clock term is already satisfied. Cutscene state is read from
  `AGNCutsceneEndpoint::IsPlaying()` (`GNCutsceneEndpoint.h:181`, public) because the
  GameMode's own helper over that iteration is `protected` and the GameMode is not this
  lane's file — the iteration is repeated, the rule is not.
- Busy voice lane → **retryable** (row stays pending); permanent refusal (no voice subsystem,
  voice refused) → **latched** with `LATCHED-ON-FAILURE`, so a failure is one line, not a
  per-frame flood. `HasFired`/`GetFiredCount` are the observation seams the tests read.

---

## 3. The interaction key — R, and why it was not ambiguous

Measured census of `EKeys::R` in `Source/` **after** this change: 4 hits, and every one is
this change or a comment describing it — `GNCharacter.cpp:354` (the single binding source),
`GNCharacter.cpp:425` (the legend row's key), `GNCharacter.h:212` (the doc block naming the
pre-change census), `GNMenuSystem.cpp:3514` (a concurrent lane's rebind-exclusion comment).
Before the change the census was zero. The rest of the table: W/A/S/D+arrows Move, Mouse2D
Look, F flashlight, Ctrl listen, Q peek, **E hide**, C crouch, Shift sprint, Space jump, Esc
menu. README §3's only key reservation was E, and E is Hide's
(`GNCharacter.h:193-199`; `:167-171` records Q was chosen so E stayed free). R is therefore
the least-conflicting free key and is the keyboard's conventional read/reload key.

Corroboration from a concurrent lane: `GNMenuSystem.cpp:3501-3522` excludes `GNIA_Interact (R)`
from rebinding **by name**, on the stated ground that `GetInteractKey()` is the one owner read
by both the MapKey call and the note prompt. This lane does not depend on that file; it is
cited as an independent measurement that the key is single-owner.

Current bootstrap, measured: **11 `UInputAction`s / 18 `MapKey` entries / 15 `BindAction`
calls** (`GNCharacter.cpp:236-247` + `:343`; `:269-344`; `:996-1023`). Bound on `Started`,
not `Triggered`, so a held R reads one note once.

---

## 4. GAPS — what the design wants that does not exist (nothing invented)

1. **Grandma's opening warning line is not on disk.** GDD.md:67: «Если дедушка проснётся —
   не шуми. Он всегда ходит, когда дождь». The 44 shipped lines contain `grandma_01`..`04`
   but no take of that sentence; the phone cluster opens with `grandma_01` instead. A new
   take (RU/EN) is owed by an audio lane before this line can exist.
2. **No telephone FX or treatment exists.** No ring, pickup click, or handset band-pass in
   `Content/` or the mastered tree, and `GNAudioPlayMap.cpp:181-183` already logs the same
   absence for the "тёплый голос в наушнике" characterisation (GDD.md:113). The beats are dry
   voice until an audio lane authors it.
3. **The shipped cutscenes carry none of the phone keys.** `design_voice_triggers.md:30`:
   9 distinct keys across 3 assets — CS_01 = grandpa_01/ignat_02/ignat_03/grandpa_02; CS_02 =
   ignat_05/ignat_08/grandpa_04; CS_03 = grandma_03/grandpa_08. SEQUENCER_BUILD_SPEC's
   INTRO.4/INTRO.5 phone keys are absent, which is why the cluster is authored as gameplay
   beats after the cutscene (the cutscene veto guarantees "after") rather than inside it.
4. **Double-ownership retirement condition.** If CS_01/CS_03 are later re-authored to carry
   `grandma_01/02/04` or `ignat_09`, the matching phone rows must be deleted in the same
   change — the veto only prevents overlap *while a cutscene plays*; after it ends both
   owners would fire the same line. This is the Ignat03 double-owner defect, and
   `PhoneMap.BeatsNameTheDesignsLines` already forbids re-owning CS_03's `grandma_03`.
5. **Docs lane:** README §3's controls table has no R/read row; the menu legend (settings
   section) and the rebind screen already pick the row up automatically from
   `ControlLegend()`.

---

## 5. Tests — 11, new file `Source/GrandpaNight/Tests/GNNarrativeTests.cpp` (1223 lines; 1156 at landing, grown by §7.4 and §7.5)

All under `NightWithGrandpa.Narrative.*`, flags `EditorContext | CommandletContext |
ProductFilter`, wrapped in `WITH_DEV_AUTOMATION_TESTS`. Each test's doc comment carries its
sabotage recipe; the table below is the receipt copy.

| # | Test (line) | What it holds | Sabotage → expected red |
|---|---|---|---|
| 1 | `NoteTable.RowsAreWellFormed` (:312) | 7 rows, unique ids, known levels, non-empty fields, RU≠EN, finite locations, exactly 3 GDD quotes, factory 4 / park 0 / tower 1 / home 2 | set one row's `BodyEn` to `TEXT("")` → that row's non-empty assertion fails by id |
| 2 | `NoteTable.GddPhrasesAreOnDiskAndInTheTable` (:407) | GDD.md:81 contains the three phrases **and** the three `bGddQuote` rows quote them | reword the 1979 body in `GNNoteTable.cpp` («всё чисто»→«чисто») → the substring assertion for `factory_workorder_1979` (GDD-side stays green: the test separates "the GDD says this" from "the table still quotes it") |
| 3 | `NoteTable.PlacementMatchesTheLevelGeometry` (:468) | every coordinate against measured geometry (factory ±5950 & z 100..400 & machine face; Home rects; tower z>1600≤1721, radius >348 ≤500) | move `tower_workorder_rounds` to `FVector(-430,0,100)` → the Z4 deck-height assertion |
| 4 | `NoteSubsystem.CollectsOnce` (:561) | first true / second false, counts, unknown id refused, reset | drop the `Collected.Contains` guard in `MarkCollected` → "the second read is not a first time" |
| 5 | `NoteActor.ReadsThroughTheCharacterHook` (:619) | spawns pawn+note; no-note refusal; prompt names `GetInteractKey`; register→`TryInteract` true; collected once; re-read shows but does not count; typo id refused even when nearest; EN switch; unregister→refusal | remove `Notes->MarkCollected(NoteId)` in `ReadNote` → "the note counts as collected" (text assertions stay green — show-always/count-once split); second: make `ResolveLanguage` always RU → the two EN assertions |
| 6 | `PhoneMap.BeatsNameTheDesignsLines` (:728) | 4 rows vs a transcription of the design (not read from the product table); no two beats share a line; no beat re-owns CS_03's `grandma_03` | point `IntroNotByWindow` at `Grandma01` → per-beat line assertion; or add a `Grandma03` beat → CS_03-ownership assertion + row count |
| 7 | `PhoneMap.GateIsTimeCutsceneAndZone` (:810) | six cases: before-second refuse, at-second fire, cutscene veto, out-of-zone refuse, both refusals, late frame fires | delete `bPlayerInZone &&` in `ShouldFirePhoneBeat` → the out-of-zone case |
| 8 | `PhoneMap.IntroLinesDoNotOverlap` (:846) | reads `subtitles.json`; both intro gaps ≥ the previous line's longest take in RU and EN, and ≤ longest+1.0 s (so "fixed" cannot mean "pushed a minute apart") | move `IntroNotByWindow` to `13.0f` → inside `grandma_01`'s 3.351 s RU take |
| 9 | `PhoneCall.RefusesToCutAnActiveLine` (:915) | first beat speaks; second refused; active line unchanged; None/Count refused | delete the `GetActiveLineId() != None` guard in `PlayPhoneCallBeat` → second beat accepted, active line changes |
| 10 | `Interaction.KeyIsFreeAndInTheLegend` (:973) | CDO action named `GNIA_Interact`; exactly one mapping uses R and it is Interact; exactly one legend row for the verb with `Keys`/`MappedKeys` = the interact key; exactly one legend row claims R | change `GetInteractKey()` to return `EKeys::T` → legend-vs-context assertion (prompt would name a key nobody listens for) |
| 11 | `PhoneCallSubsystem.EvaluateBeatsFiresEachRowOnce` (:1058) | World A: before-second / wrong-level / cutscene veto all 0 and unlatched; fires at 12; re-pass 0; due row at 16 deferred by a speaking lane **unlatched**; reset clears. World B: 449 →0 (one second below the 450 s row); out-of-zone →0 unlatched; no-pawn in zone →0; in-zone with pawn at 450 →1 latched | remove `Fired.Add(Row.Beat)` after a successful dispatch → "a second pass at the same second fires nothing"; second: remove the busy-lane `break` → the deferral assertions (row latched instead of waiting) |

**NOT RUN.** This lane is edit-only (no build, no editor). Zero compile or suite evidence
exists for the above; the first build lane must run `_staging/run_suite.ps1` and expect
+11 tests. See §7 for the three non-owned reds that will appear unless their owners land §6.

---

## 6. OWED BY OTHER OWNERS — measured, not edited (file ownership)

The 11th `UInputAction` breaks three assertions in two non-owned test files. Exact fixes,
re-measured this session:

1. ✅ **DONE — taken by this lane after an ownership extension, see §7 addendum (kept below
   as the instruction record).** `Source/GrandpaNight/Tests/GNFearToolsTests.cpp` — test
   `NightWithGrandpa.GNFearTools.Input.EveryVerbHasAKey` (:1716):
   - after the Hide row at `:1786`, add
     `AddRow(CDO->InteractAction, TEXT("GNIA_Interact"), { TEXT("R") });`
   - `:1927-1929` comment: "an eleventh action already fails DIRECTION 1" → the eleventh now
     exists WITH a row; the hypothetical is the twelfth, and "Ten since the DEFEND lane added
     HideAction (E)" → "Eleven since … GNIA_Interact (R)".
   - `:1930-1931`: `Declared.Num(), 10` → `11` (and the message string "exactly ten input
     actions" → eleven).
   - Without these: DIRECTION 1 fails by name (new action matches no row) + the count
     assertion reds. `:1828`'s "eleventh verb breaks …" comment is also now history.
2. `Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp` — test
   `NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings` (:4646):
   - `:4708-4712` `Actions` array: add `CDO->InteractAction`. Without it `:4821`
     `ControlLegend().Num() == Actions.Num()` reds (11 vs 10).
   Test `NightWithGrandpa.Menu.Widget.SettingsPageCarriesTheControlsLegend` (:4904):
   - `:5004-5005` `312.0f` → `336.0f` and "eleven lines" → "twelve lines" (32 + 12×24 + 16 =
     336; the formula is `GNMenuLayout::TextSectionHeight`, one owner).
   - `:4996-5002` comment block: "eleven lines of 24 (the heading plus ten verbs) … = 312" →
     twelve lines / eleven verbs / 336. `:4969` wording "no empty eleventh line" → twelfth.
   - Without the 312→336 change: red at `:5004`.
3. `README.md` §3 controls table — add the R / «прочитать» row (docs lane; the product legend
   and the rebind screen pick it up from `ControlLegend()` already).
4. Level lane — place the 7 `AGNNoteActor` instances per §1.5. No Config, no cook changes
   needed for this lane (no new Content asset; the actor class is C++ and spawnable).

Measured non-breakers, for the gate lane's reassurance: `GNMenuWidgetRenderTests.cpp` sizes
its full-page canvas at a literal `FullHeight = 1900` and asserts
`GetContentHeight() <= FullHeight` — the settings page moves 1436 → 1460 px (+24 for the new
legend line) and still fits; no literal 1436 is asserted anywhere. `GNMenuSystem.cpp`'s
rebind screen treats `GNIA_Interact` as non-rebindable by name and therefore does not need a
change (its own concurrent edit already cites `GetInteractKey()`).

---

## 7. UNVERIFIED / risks the next lane must close

- **Compile:** `UNVERIFIED` — no build allowed in this lane. All 11 tests and both edited
  subsystems are unbuilt. Known compile-risk points to watch first: the `EGNPhoneBeat`
  enum's `static_assert` and UENUM placement, `UTickableWorldSubsystem` include, and
  `AGNCutsceneEndpoint::IsPlaying()`'s constness (read as `const` member at
  `GNCutsceneEndpoint.h:181`).
- **Test counts:** the suite of record is untouched — this lane ran no suite. Never pair a
  count from another run with this change; the roster authority is the gate run after the
  build.
- **Expected reds if §6 is not landed in the same build: exactly 2** — both in
  `GNMenuWidgetTests.cpp` (`ControlsLegendMatchesTheRealBindings` Actions array;
  `SettingsPageCarriesTheControlsLegend` 312→336), routed to w-ui2. The third,
  `NightWithGrandpa.GNFearTools.Input.EveryVerbHasAKey`, is landed in §7.1. These are
  ownership handoffs, not product regressions.
- **In-world readability:** proven only in a synthetic world (test 5). No note exists in any
  `.umap` yet, so "a player can read note X on level Y" is a level-lane claim, not this
  receipt's.
- **Voice audibility:** `PlayPhoneCallBeat` proves dispatch and refusal; a human listen is
  still owed, as with every voice receipt in this project.
- **The phone map's four lines were UNWIRED before this lane;** after it, their caller exists
  but nothing proves the *perception* of a ringing phone (no FX — GAP 2).

---

## 8. Commands run (bounded; the evidence behind every number above)

- `wc -l Source/GrandpaNight/Narrative/*.{h,cpp} Source/GrandpaNight/Tests/GNNarrativeTests.cpp`
  → 2458 lines total; per-file table §1.1.
- `grep -rn "EKeys::R\b" Source/` → 4 hits, all attributable to this change (§3).
- `grep -n "MakeAction(TEXT\|IMC->MapKey\|BindAction(" Source/GrandpaNight/Character/GNCharacter.cpp`
  → 11 MakeAction / 18 MapKey / 15 BindAction at the lines quoted in §3.
- `grep -n "Если дедушка проснётся\|не сидеть у окна\|Сюжетная прялка\|звонок бабушки\|стены с накладными" GDD.md`
  → :67, :114, :81, :225, :226 — the five GDD citations in the map/table.
- `Audio/Voice/subtitles.json` durations re-read: `grandma_01` 3.351/3.119, `grandma_02`
  1.961/1.883, `grandma_04` 1.757/1.811, `ignat_09` 3.518/2.355, `grandma_03` 2.039/3.706.
- `_staging/eo_full_factory.json` (label-keyed), `_staging/build/build_home_umap.py:48,51,84,88`,
  `_staging/build/build_tower_umap.py:68-70` → every anchor coordinate in §1.3.
- `sed -n` reads of `GNAudioPlayMap.cpp:184-193` and `design_voice_triggers.md` rows 9/19-22
  / line 30 → the line-binding corroboration and GAP 3.
- `git status --short` on the owned paths → exactly 4 `M` + 2 `??`, nothing else.

---

## §7 addendum — GNFearTools handoff taken post-close (2026-12-08)

Ownership extension: exactly one file, `Source/GrandpaNight/Tests/GNFearToolsTests.cpp`.
`GNMenuWidgetTests.cpp` is routed to w-ui2 and was not touched.

### What changed (my hunks only — 3, **+14 / −7**)

1. `FGNInputBindingsTest`, binding table (`:1787-1791`): after the Hide row, 4 comment lines +
   `AddRow(CDO->InteractAction,   TEXT("GNIA_Interact"),   { TEXT("R") });` (`:1791`) before
   the Jump row.
2. DIRECTION 1 comment (`:1832-1837`): "an eleventh verb breaks" → "a twelfth verb breaks",
   plus the note that InteractAction added its row in the same change as the action.
3. The count (`:1934-1939`):
   - old: `// …an eleventh action… Ten since the DEFEND lane added HideAction (E).` +
     `TestEqual(TEXT("the character declares exactly ten input actions"), Declared.Num(), 10);`
   - new: `// …a twelfth action… Eleven since the narrative lane added InteractAction (R); the tenth was the DEFEND lane's HideAction (E).` +
     `TestEqual(TEXT("the character declares exactly eleven input actions"), Declared.Num(), 11);`

**Diffstat:** the file's diff vs HEAD is **+43 / −22**, of which **this lane is +14 / −7**
(the three hunks above). The rest is the P1-2 night-retune lane's battery edits already in the
working tree (360→480 s, `>`→`>=`, GDD.md:44→:93) — left byte-identical, not mine.

**Literal-ten sweep, every hit stated:** `:1930/:1931` live count → fixed; `:1929` "Ten
since…" → fixed; `:1827` "an eleventh verb" → "a twelfth" (the eleventh now exists); `:1737`
"a hand-listed nine" → accurate HISTORY of the pre-census test shape, left; `:1920` "eleven
keys before peek, twelve after" → a quoted WRONG comment kept as history (F15), left; `:25`
"The header used to say 'Twelve tests'" → test-count history, unrelated, left. `:1861`
`TotalMapKeyEntries` is only printed via `AddInfo`, never asserted, so the 17→18 MapKey growth
needs no edit; `Tabulated.Num()` vs `Declared.Num()` is set-based, so the added row is the only
required change.

No build: the assertion is unrun. At runtime it reads the CDO's real UPROPERTY census, so `11`
is a construction-time claim until the next build proves it.

### §7.2 APPLIED — the phone finale beat retimed 330→450 for the 480 s retune (approved)

The working tree adopted owner ruling #3 (P1-2): `Source/GrandpaNight/GrandpaNightGameMode.h:516`
reads `RealSecondsPerGameHour = 80.0f`, i.e. **480 s on every level** (was 60 / 360; ruling at
`_staging/roadmap/owner_rulings_2026-12-08.md:11`). The beat's design intent is "the last
half-minute of the night", which on 480 s is **450.0** — the row fired correctly at 330 either
way, but only 450 makes the stated intent true. Approved and applied the same day; the line
still finishes by 453.52, before CS_03.

Changes (11 insertions / 10 deletions across 4 files; measured with `git diff --no-index`
against pre-edit snapshots, because every Narrative/ file and the test file are untracked):

- `GNPhoneCallMap.cpp` (+5/−4): top timing comment 330/360 → 450/480 with the derivation; the
  row `:59` `330.0f` → `450.0f`.
- `GNPhoneCallSubsystem.h` (+1/−1): `:28` "450 s on Home".
- `GNPhoneCallSubsystem.cpp` (+1/−1, one line beyond the three-file grant, disclosed): `:76`
  also said "18 s of 360" about the park night — same retune fact, corrected to "of 480";
  revert on request.
- `GNNarrativeTests.cpp` (+4/−4): World B literals re-derived, not pattern-replaced —
  `EvaluateBeats(449.0f, …) → 0` (one second below the row, same below-row semantics the test
  used at 329), and the three `330.0f` calls → `450.0f` (out-of-zone, unprovable-zone,
  in-zone-fires). No "one second above the row" call exists in this test; the re-pass latch is
  World A's job.

### §7.3 APPLIED — the battery derivation's night-length claims fixed to the live 480 s clock

Task from the orchestrator: the anchor paragraph at `GNCharacter.h:1037-1047` still asserted
`60.0f` / `GrandpaNightGameMode.h:416` / `6 x 60 = 360 s` after the P1-2 retune landed
`80.0f`. Every pointer below was read in THIS session and is quoted from that read — none was
carried from the brief, from the orchestrator, or from another lane.

**Live facts (re-verified after the edit):** `GrandpaNightGameMode.h:516`
`float RealSecondsPerGameHour = 80.0f;` · `GrandpaNightGameMode.cpp:1810`
`CurrentGameHour += DeltaSeconds / RealSecondsPerGameHour;` · `GrandpaNightGameMode.cpp:1875`
`if (CurrentGameHour >= 6.0f)` · the wall-time comment is `GrandpaNightGameMode.cpp:1803`
("`6 * RealSecondsPerGameHour` seconds of WALL time whatever the frame rate"; the
`:1679-1685` the block carried was the pre-P1-2 range) · ruling
`_staging/roadmap/owner_rulings_2026-12-08.md:11` ("80 s/game-hour … 480 s on every level …
Battery headroom goes 120 s → 0 (accepted)") · `GDD.md:93` = «фаза 2 — реальные 8 минут до
6:00».

**Each site, stated:**

1. h `:1037-1051` (pacing anchor): `60.0f`→`80.0f`, `h:416`→`h:516`, `cpp:1686`→`cpp:1810`,
   `cpp:1743`→`cpp:1875`, comment range `:1679-1685`→`:1803`, `6 x 60 = 360 s`→
   `6 x 80 = 480 s` (keeping "it was 6 x 60 = 360 s before the retune"). The old sentence
   "GDD … 480 s, so a designer-authored night may be up to 480" is replaced by the post-retune
   truth: the GDD's 480 IS the shipped night, and the capacity invariant below is the
   zero-headroom case the owner accepted.
2. h `:1055-1056` (capacity doc): "1.33x the shipped 360 s" → "since the 2026-12-08 P1-2
   retune it is exactly the shipped night too (it was 1.33x the old 360 s)".
3. h `:1059-1060` (capacity doc): "at the worst legal night length reaches it at exactly zero"
   now names that case as the accepted zero-headroom consequence.
4. h `:1061` (capacity doc): "A capacity under 360 s" → "under 480 s".
5. h `:1082-1083` (recovery doc): "over a 360 s night, 180 s in the beam and 180 s in the
   dark" → "over a 480 s night, 240 s … 240 s" (the 50 % break-even duty cycle is unchanged by
   construction; only the night it is measured against moved).
6. h `:1779` (FloorSafeBandCm's measured-defect history): "On a 360 s packaged night" → "On a
   packaged night under the then-shipped 360 s clock" — the w53 receipt stays a receipt; its
   clock is marked, not falsified.
7. cpp `:85` (crouch history): "A live 360 s PIE night" → "A live PIE night under the
   then-shipped 360 s clock" — same treatment.
8. cpp `:2736` (hard-cutoff block): "dark out of a 360 s night — 13 %" → "out of a 480 s
   night — 10 %" (48/480 re-derived; 48/360 = 13.3 % was the old arithmetic).

**Sweep result:** grep for `360|60\.0f|:416|6 x 60|13 %` across both files now leaves only the
four explicitly historical mentions (`h:1045`, `h:1056`, `h:1779`, `cpp:85`). No live
night-length claim remains. `GameplayHomeTests.cpp:1658`'s "480 … against a 360 s night → 120 s
headroom" is already framed as history by the P1-2 lane's retune paragraph at `:1660-1666`
(non-owned file; left).

**Diffstat (this comment pass, `git diff --no-index` against pre-edit snapshots in
`C:\Users\Ignat\AppData\Local\Temp\w17_retime2`):** `GNCharacter.h` **+26 / −19** (5 hunks at
snapshot lines 1037 / 1051 / 1054 / 1076 / 1773) · `GNCharacter.cpp` **+2 / −2** (hunks at
85 / 2736). Cumulative worktree-vs-HEAD for the pair is **+201 / −33** — that total is the
whole narrative lane (the Interact work dominates); this pass is the numbers above, not that
total.

**Disclosure, corrected.** The header grew **+7 lines net** (anchor +4, capacity doc +2,
FloorSafeBand history +1; the recovery doc was line-neutral). Citations to old lines 1056–1775
therefore moved **+6**, lines ≥1776 moved **+7**. The four pointers first reported
(`GameplayHomeTests.cpp:1656-1657` citing `GNCharacter.h:1063`/`:1071`, `:1671` citing
`:1136`/`:1143`) were exact before this pass and moved +6 to **`:1069` / `:1077` / `:1142` /
`:1149`**. The orchestrator then extended ownership (comment-only) to sweep every
`GNCharacter.h` pointer in `Source/` except `GNMenuWidget*`/`GNMenuSystem*`; that sweep is
§7.3a, and it found the drift is much older and wider than this pass.

### §7.3a APPLIED — GNCharacter.h pointer sweep (comment-only, 2026-12-08)

Method: for every site, read the citing sentence → identify the symbol it names → grep that
symbol in the CURRENT `GNCharacter.h` → replace the number with the declaration's line. No
offset arithmetic. **Class `moved` = the cited number equaled the symbol's line in the pre-pass
snapshot (`C:\Users\Ignat\AppData\Local\Temp\w17_retime2\GNCharacter.h`); `already-stale` =
it did not — the header had already grown ~359 / ~207 / ~137 lines above those symbols in
earlier waves, so the citation was wrong BEFORE this pass.**

**Counts: of the 33 enumerated sites — 7 moved-by-pass (8 numbers), 25 already-stale
(28 numbers), 1 mismatched (reported, not edited).** For sentence coherence, 11 further sites
(15 numbers) in the same citing sentences were also corrected; all already-stale.
**Total: 43 sites / 51 number replacements, 44 changed lines, 11 files.** Verified after the
edits: every `GNCharacter.h:` citation in the swept files now names the measured declaration
line; the only surviving old number in that set is the deliberate quote at
`GameplayHomeTests.cpp:1051` (below).

| Citing site | Was | Symbol it names | Now | Class |
|---|---|---|---|---|
| **GNThreat.h** | | | | |
| `:90` | `:1312` | `FootstepNoiseLoudness` 0.55 (walk loudness) | `:1677` | already |
| `:91` | `:971` | `SprintNoiseLoudnessMultiplier` 3.0 | `:1184` | already |
| **GNVerbDriver.cpp** | | | | |
| `:277` | `:1337` | `LandingNoiseLoudness` 0.9 | `:1702` | already |
| `:280` | `:1325` | `FallDeathHeight` 150 | `:1690` | already |
| `:283` | `:1071` | `FlashlightBatteryDrainRate` 1.0 | `:1077` | **moved** |
| `:655` | `:1337` | `LandingNoiseLoudness` | `:1702` | already |
| `:665` | `:1312` | `FootstepNoiseLoudness` | `:1677` | already |
| `:672` | `:1316` | `CrouchedNoiseMultiplier` 0.45 | `:1681` | already |
| `:699` | `:1136` | `DyingFlashlightNoiseLoudness` 0.35 | `:1142` | **moved** |
| **GNVerbDriver.h** | | | | |
| `:157` | `:1071` | `FlashlightBatteryDrainRate` | `:1077` | **moved** |
| `:213` | `:941` | `WalkSpeed` 240 | `:1154` | already |
| `:215` | `:953` | `SprintSpeed` 400 | `:1166` | already |
| `:227` | `:1325` | `FallDeathHeight` | `:1690` | already |
| `:323` | `:1337` | `LandingNoiseLoudness` (field) | `:1702` | already |
| `:626` | `:1337` | `LandingNoiseLoudness` | `:1702` | already |
| `:631` | `:1325` | `FallDeathHeight` | `:1690` | already |
| `:793` | `:1077` | `private:` access specifier | `:1357` | already |
| `:794` | `:1325` | `FallDeathHeight` (abbreviated 2nd) | `:1690` | already |
| `:1103` | `:953` | `SprintSpeed` | `:1166` | already |
| **GNVerbDriverFallGuardTests.cpp** | | | | |
| `:691` | `:1077` | `private:` access specifier | `:1357` | already |
| `:691` | `:1325` | `FallDeathHeight` (abbreviated 2nd) | `:1690` | already |
| `:693` | `:941`/`:953` | `WalkSpeed`/`SprintSpeed` (protected) | `:1154`/`:1166` | already |
| **GNVerbDriverTests.cpp** | | | | |
| `:57` | `:1071` | `FlashlightBatteryDrainRate` | `:1077` | **moved** |
| **GNHudWidgetTests.cpp** | | | | |
| `:901` | `:1109` | `BatteryFlickerHz` 7 | `:1116` | already (off-by-one: pointed at the `UPROPERTY` line) |
| `:901` | `:1113` | `BatteryFlickerHzCritical` 12 | `:1120` | already (same) |
| **GameplayHomeTests.cpp** | | | | |
| `:1034` | `:1325` | `FallDeathHeight` | `:1690` | already |
| `:1656` | `:1063` | `FlashlightBatteryCapacity` | `:1069` | **moved** |
| `:1657` | `:1071` | `FlashlightBatteryDrainRate` | `:1077` | **moved** |
| `:1671` | `:1136` | `DyingFlashlightNoiseLoudness` | `:1142` | **moved** |
| `:1671` | `:1143` | `DyingFlashlightNoiseInterval` | `:1149` | **moved** |
| `:1051` | `:1043` | — | **no edit** | **MISMATCH (report)** |
| **GameplayParkTests.cpp** | | | | |
| `:1311` | `:1309` | `FootstepIntervalDistance` 120 | `:1674` | already |
| `:1348` | `:1309` | `FootstepIntervalDistance` | `:1674` | already |
| **GameplayFactoryTests.cpp** | | | | |
| `:434` | `:1312` | `FootstepNoiseLoudness` | `:1677` | already |
| `:435` | `:971` | `SprintNoiseLoudnessMultiplier` | `:1184` | already |
| `:839` | `:1312` | `FootstepNoiseLoudness` | `:1677` | already |
| `:840` | `:971` | `SprintNoiseLoudnessMultiplier` | `:1184` | already |
| **GameplayTowerTests.cpp** | | | | |
| `:164` | `:1325` | `FallDeathHeight` | `:1690` | already |
| `:165` | `:108`/`:772`/`:1077` | `public:`/`protected:`/`private:` specifiers | `:127`/`:979`/`:1357` | already |
| `:167` | `:636`/`:639` | `GetWalkSpeed()`/`GetSprintSpeed()` | `:773`/`:776` | already |
| `:185` | `:636` | `GetWalkSpeed()` | `:773` | already |
| `:186` | `:639` | `GetSprintSpeed()` | `:776` | already |
| `:187` | `:1325` | `FallDeathHeight` | `:1690` | already |
| `:714` | `:1325` | `FallDeathHeight` | `:1690` | already |
| `:720` | `:1325` | `FallDeathHeight` | `:1690` | already |
| **GNChaseTests.cpp** | | | | |
| `:114` | `:1325` | `FallDeathHeight` | `:1690` | already |
| `:1178` | `:1327-1337` | `LandingNoiseLoudness` doc block + declaration | `:1692-1702` | already |
| `:2227` | `:1325` | `FallDeathHeight` | `:1690` | already |

**The one mismatched line:** `GameplayHomeTests.cpp:1051` — `"FallDeathHeight 150 cm at
GNCharacter.h:1043"` is a QUOTED citation inside the paragraph whose next lines say "None of
those lands on the thing it names". It is deliberately wrong history; editing the number would
falsify the quote. Left untouched and reported.

**Out of the enumerated set, NOT touched (numbers below the :1037 threshold; several are
visibly stale against the same current header and need a follow-up grant):**
`GNVerbDriver.h:675` (`:318-334`), `GNVerbDriver.h:874` (`:886`), `GNVerbDriverTests.cpp:1038`
(`:316-334`), `GameplayHomeTests.cpp:99` (`:772`), `:102-104`/`:386-388` (`:864`/`:929`/`:936` —
the same three fields now at `:1077`/`:1142`/`:1149`), `:1036` (`:752`), `:718` (`:226`/`:822`),
`GameplayParkTests.cpp:1033`/`:1040`/`:1161`, `GNChaseTests.cpp:645` (`:762`), `:861`
(`:913-929`), `GNAudioFootstepTests.cpp:28` (`:762`), `:416` (`:633`), `GNTestAccessors.h:110`
(`:929`), `GNUIStatics.{h,cpp}`, `GNHudWidget.{h,cpp}`, `GNAudioDirector.{h,cpp}`,
`GrandpaNightGameMode.cpp:2168` (`:169`), `GNThreat.h` (none left),
`Source/GrandpaNight/Character/GNCharacter.cpp:2547` (`:886`/`:891`).

Also updated in this receipt: §1.4a's `GNCharacter.h:1558` → `:1564` (the anchor added 6 lines
above it) and the §1.4 table's `:1371`/`:1376` → `:1377`/`:1382`.

No build: comment-only changes; the compiled set is byte-identical.

### §7.4 APPLIED — lint gate: the three `CallAndMessage` findings (analyzer limitation; guards restructured, no suppression)

**What the gate said.** `_staging/lint/lint_report.txt:4-6` `Verdict: FAIL` / `ExitCode: 1` /
`Findings: 4`; three are this file (`:33-35`), one is not (`GNHudWidget.cpp:332:24`,
`clang-diagnostic-deprecated-declarations`, `'SetBrushSize' is deprecated` — routed to that
file's owner, NOT edited here):

```
GNNarrativeTests.cpp:575:34: error [clang-analyzer-core.CallAndMessage] Called C++ object pointer is null
GNNarrativeTests.cpp:635:35: error [clang-analyzer-core.CallAndMessage] Called C++ object pointer is null
GNNarrativeTests.cpp:929:35: error [clang-analyzer-core.CallAndMessage] Called C++ object pointer is null
```

**The analyzer's path (quoted).** For each finding the note chain is the same
(`_staging/lint/lint_raw.log:350-371` site 1, `:377-398` site 2, `:404-425` site 3): the fixture
constructor leaves `World` null on its `GEngine == nullptr` early return
(`:353` `:171:11: note: Null pointer value stored to 'TestWorld.World'`, `:356-359` `:105:8
Assuming the condition is true` / `:105:4 Taking true branch`), then the skip guard is taken as
possibly false (`:365` `:570:6: note: Assuming the condition is false`) and the `GetSubsystem`
deref is reported (`:371` `:575:34: note: Called C++ object pointer is null`). The analyzer
believes the skip can be bypassed while `World` is null — because it does not model
`FAutomationTestBase::TestTrue`'s return value.

**Why that is an analyzer limitation, not a real null path — proven from engine source.**
`E:/fortnite/UE_5.9/Engine/Source/Runtime/Core/Private/Misc/AutomationTest.cpp:2796-2804` (read
this session):

```cpp
bool FAutomationTestBase::TestTrue(const TCHAR* What, bool Value)
{
	if (!Value)
	{
		AddError(FString::Printf(TEXT("Expected '%s' to be true."), What), 1);
		return false;
	}
	return true;
}
```

`TestTrue` returns its argument, so `!TestTrue(*UnusableReason(), IsUsable())` is true exactly
when `IsUsable()` is false, and `IsUsable()` is `World != nullptr` (`GNNarrativeTests.cpp:161`).
Every runtime path that reaches a `TestWorld.World->` deref has a non-null `World`. The call is
out-of-line, so the analyzer treats its return as an unconstrained bool — hence the false
positive. **Verdict for all three: analyzer limitation, not a defect.**

**The edit — five guard lines, one-line replacements, file length unchanged (1156 lines before
and after, so no line pointer in this file or any citation of it moves).** The three flagged
sites plus the two same-pattern sites in `FGNNarrativePhoneCallDriverTest`'s two worlds that
this run did not flag (`:1073`/`:1121`), fixed in the same pass so the next gate run cannot
flag them:

- `:570`, `:630`, `:924` (flagged) and `:1073`, `:1121` (same pattern) now read:
  `if (!TestTrue(*TestWorld.UnusableReason(), TestWorld.IsUsable()) || TestWorld.World == nullptr)`

Runtime semantics are identical: the `TestTrue` call stays first, so on a real null world the
test still records the "no world" error and the added term is never evaluated (short-circuit).
The disjunct is redundant with `IsUsable()` by construction — it exists so the null branch is
visible on the control-flow path the analyzer walks. A trailing comment at `:161` records why.
**No suppression: `grep -c NOLINT` on this file = 0.** All nine `TestWorld.World->` deref sites
(`:575`, `:635`, `:636`, `:644`, `:646`, `:688`, `:929`, `:1078`, `:1126`) are dominated by one
of the five guards.

**Proof — the gate's own command, re-run on this TU.** Invocation copied from
`_staging/lint/lint_raw.log:346` (same DB, `DbTimestampUtc 2026-12-08T13:43:14Z`, same
`--config-file=E:\GNight\.clang-tidy`, same `--warnings-as-errors=*`; paths passed with
forward slashes under Git Bash, which MSYS leaves intact — the backslash spellings were mangled
by the shell). Result:

```
589 warnings generated.
Suppressed 589 warnings (589 in non-user code).
EXIT=0        (17.4 s)
```

Zero findings on the TU; before the edit the same command produced the three errors above.
⚠ The merged gate run after the build remains the authority for the whole tree — this re-run
proves this file only, against the pre-build DB. No build was run in this lane.

### §7.5 APPLIED — suite red: `GddPhrasesAreOnDiskAndInTheTable` (the TEST's search logic, not the product; 2026-12-08)

**The red.** The w17 merged attempt's `-nullrhi` suite (351 found / 340 Success / 11 Fail,
build+lint green) failed `NightWithGrandpa.Narrative.NoteTable.GddPhrasesAreOnDiskAndInTheTable`
with **THREE** assertion errors — the lead's report named two; the log carries all three
(`_staging/testrun_w17_nullrhi.log.copy:8038` `Test Completed. Result={Fail}`, `:8040-8042`):

```
:8040 Error: Expected ''factory_workorder_1979' quotes the GDD phrase 'проверил карусели, всё чисто' verbatim' to be true.
:8041 Error: Expected ''factory_workorder_1983' quotes the GDD phrase 'грипп, в цех не пошёл' verbatim' to be true.
:8042 Error: Expected ''factory_workorder_1987' quotes the GDD phrase 'внук родился, карусели починил' verbatim' to be true.
```

All `GDD.md still carries the phrase …` and `… is marked as a GDD quote` assertions PASSED — only
the body-side `Contains(…, IgnoreCase)` failed, uniformly across all three rows.

**Diagnosis, in the briefed order.**

1. **The GDD still carries all three phrases.** `Grep GDD.md` finds them at `:81`; byte-level
   probe (Python, this session): GDD.md is BOM-less valid UTF-8, 45 102 B, each lowercase phrase
   occurs exactly once. `git diff --stat GDD.md` = `1 file changed, 4 insertions(+), 4 deletions(-)`
   — w-gdd amended `:79`, `:95`, `:208`, `:227` (hood beats, death sentence) and **`:81` is not in
   the diff**. Nothing was legitimately removed; `GDD.md:81` remains the phrases' home.
2. **The table bodies are correct product text and were in the built binary.** `GNNoteTable.cpp`
   (BOM-less valid UTF-8, 8 259 B) carries `Проверил карусели, всё чисто. …` (`:28`),
   `Грипп, в цех не пошёл. …` (`:38`), `Внук родился, карусели починил. …` (`:49`) — the GDD
   phrases sentence-initial with a capital. File mtime **16:01:48** vs build log
   `_staging/w17_build.log` **19:51:28** and suite copy **19:53:40**, so the binary compiled this
   text — no stale-binary explanation. **No product, table, or GDD edit is warranted.**
3. **The defect is the test's search mechanism, proven from engine source (no runtime needed).**
   `FString::Contains(SubStr, ESearchCase::IgnoreCase)` → `Find` → `TCString::Strnistr`
   (`Runtime/Core/Private/Containers/String.cpp.inl:478-480`) → first-letter gate
   `StrChar == FindInitial` (`Public/Misc/CString.h:905`) with both sides folded through
   `TChar::ToUpper` (`CString.h:893`, `:905`). That fold is documented **ASCII-only**:
   *"Only converts ASCII characters, same as CRT to[w]upper() with standard C locale"*
   (`Public/Misc/Char.h:77-91`). A Cyrillic `П` (U+041F) and `п` (U+043F) therefore never compare
   equal. The GDD phrases sit **lowercase mid-sentence** (GDD-side check passes byte-exact); the
   bodies start the sentence with a **capital** (every body-side check fails). Control pair:
   `проверил…` is NOT in the 1979 body while `Проверил…` IS — first character only.

**The fix — implement the rule the table header states, in the test.** `GNNoteTable.h:26-35`:
*"the phrase is kept VERBATIM in Russian (matching is case-insensitive only on the first letter,
because a sentence starts with a capital)"*. New helper
`ContainsQuoteIgnoringFirstLetterCase(Text, Phrase)` (`GNNarrativeTests.cpp:89-152`): exact
case-sensitive containment first, else flip the phrase's first character's case (ASCII a-z/A-Z,
Cyrillic а-я/А-Я, ё/Ё) and contain again — every other character stays exact, which is stricter
than the old `IgnoreCase` intent and matches the documented design. Both call sites converted:
the GDD-side check (now `:510`) and the body-side check (now `:521`); comment at `:483-486`
records why. No suppression (`grep -c NOLINT` = 0). Test file 1156 → **1223 lines** (§7.4's
"1156" was the length after the lint pass).

**Evidence (this lane ran no build).**

- Algorithm mirror — Python, exact port of the helper, run on the live file contents: GDD-side
  True ×3; body-side True ×3; the test's own sabotage recipe (`Проверил карусели — чисто.`) →
  False; control pair exact `проверил…` absent / capitalized `Проверил…` present. The compiled
  test is owed by attempt 5 — the mirror proves the logic and the data, not the build.
- clang-tidy on this TU: the gate's command (`lint_raw.log:346`) returned **EXIT=0, zero
  findings, 17.4 s** against the then-valid DB (that run certified the §7.4 guard fix). After
  THIS edit the same command fails with the documented **BROKEN-DB** signature — `cannot specify
  '/Fo…GNNarrativeTests.cpp.obj' when compiling multiple source files` and `no such file or
  directory: '/dximplicitlyinstantiatevirtualfunction-'`, zero user-code diagnostics — consistent
  with the MSVC build having rewritten the shared `*.obj.rsp` files under the stale DB.
  Regenerating (`-RefreshDb`) is a UBT run owned by the merged lane, so the helper's lint status
  is **UNVERIFIED** until attempt 5's own gate. APIs used were checked against engine source:
  `FString::Contains(const UE_STRING_CLASS&, ESearchCase, ESearchDir)`
  (`UnrealString.h.inl:1191-1195`), writable `FString::operator[]` (`:244`), `FString::IsEmpty()`
  (`:322`).

**Sweep, because an ASCII-only fold is a class of defect.** All `IgnoreCase` occurrences in
`Source/GrandpaNight` were enumerated this session (grep, 27 pre-fix hits). The only ones whose
operands are Cyrillic were the two call sites fixed above; everything else is ASCII (level/file
names, English labels, `"stop"`, `"dB]"`) or a comment naming the API. No other lane needs a
change for this class today.


