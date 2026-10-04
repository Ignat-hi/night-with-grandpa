# Hiding mechanic — gap analysis

**Lane:** read-only analysis. **Date:** 2026-10-04. **Author:** one analysis lane.
**Scope:** what a hiding/cover/breath mechanic would be in this codebase, what the GDD
promises, what it costs, and whether it is outcome work.

**Artifacts written:** this file only. No build, no tests, no editor, no `.uasset`/`.umap`
touched. **Nothing committed.**

---

## 0. Instrument, and a hazard that must be read before any line number here

### 0.1 The search instrument was proved before any zero was reported

`rg` is not installed. All counting here is
`[System.IO.File]::ReadAllLines()` + an explicit `-match` loop, **never**
`Measure-Object -Line` (it skips blank lines) and **never** `Select-String -AllMatches`
(`.Matches` comes back empty on genuinely present text).

Controls run **first**, on `GNCharacter.h`:

| Control | Needle | Result | Meaning |
|---|---|---|---|
| positive | `GENERATED_BODY` | **1** — `L78: GENERATED_BODY()` | the instrument finds present text |
| positive | `UCLASS` | **2** — `L48`, `L75: UCLASS()` | and finds it more than once |
| negative | `ZZQQ_NOT_A_REAL_TOKEN_9911` | **0** | and does not hallucinate |

⛔ **A methodological note worth keeping.** My first positive control searched for
`GGENERATED_BODY` (two G's) and returned **0**. I briefly suspected a broken instrument.
The instrument was fine — the *needle* was wrong; the real token is `GENERATED_BODY()`.
Had I reported that zero as "this UCLASS header has no GENERATED_BODY", it would have
been a phantom-string finding, the exact species AGENTS.md §2.4 catalogues. **A zero is
only evidence after the instrument has been proved on a known-positive control.**

### 0.2 ⛔ `GNCharacter.cpp` was being rewritten while this lane read it

| File | Lines at first read | Lines at last read | mtime |
|---|---|---|---|
| `Character/GNCharacter.cpp` | **1713** | **1760** | **04.10.2026 20:15:39** |
| `GNThreat.cpp` | — | 2206 | 04.10.2026 20:14:58 |
| `Character/GNCharacter.h` | 1120 | 1120 | 02.10.2026 10:58:53 (stable) |
| `GDD.md` | 233 | 233 | 01.10.2026 13:44:07 (stable) |

`GNCharacter.cpp` gained **47 lines mid-read**. Every `.cpp` citation below was
**re-derived against the 1760-line version**; the first-pass numbers (`:181-188`, `:642-661`)
are stale and I have discarded them. `git blame` independently confirms the tree is
mid-edit — see §3.1.

`git status --porcelain` = **683 lines**. This is a working tree under active change.
`.h` and `GDD.md` are stable and their citations are safe.

---

## 1. What hiding actually is in this codebase: **nothing**

Every statement below is a module-wide scan of all **73** `.h`/`.cpp` files under
`Source/GrandpaNight`.

| Hook the design needs | Occurrences | What they are |
|---|---|---|
| `GNIA_Interact` | **1** | a comment. `GNCharacter.h:513` |
| `HideVolume` | **2** | both comments. `GNCharacter.h:139`, `:514` |
| `bInHideVolume` | **0** | — |
| `bBreathHeld` | **0** | — |
| `BreathHoldAction` | **0** | — |
| `InteractVolume` | **0** | — |
| `bInCover` / `InCover` | **0** / **0** | — |
| `bHiding` / `bHide` / `EnterCover` / `HideActor` | **0** each | — |
| `EKeys::E` (any form) | **0** | positive control `EKeys::Esc` = **1**, so the zero is real |

⛔ **The one thing that mentions a HideVolume in this project is a comment saying it does
not exist.** `GNCharacter.h:139`:

> `*  *inside a HideVolume*; that volume does not exist yet, so Space is free`

and `GNCharacter.h:512-514`:

> `bound: GDD.md:43 reserves E for cover/hide («Укрытия (E)»), and`
> `ui_spec §2.5 item N-4 files that as a separate `GNIA_Interact` action plus`
> `a HideVolume actor. Silently taking E here would collide with the GDD's`

### 1.1 ⛔ The `E`-is-reserved decision is *deliberate, documented, and test-pinned*

This is not an oversight. The source says so at `GNCharacter.cpp:243-247` (current file):

> `// Q, not E: README §3 reserves E for "укрытие / задержать дыхание" (cover /`
> `// hold-breath). That row is struck through because the verb is unbuilt, not`
> `// because it is abandoned, so taking E would spend a key a future verb is`
> `// already holding. Q is bound to nothing and appears nowhere in the project.`

And it is **asserted by a test** — `GNFearToolsTests.cpp:1655-1656`:

> `TestTrue(TEXT("peek is bound to Q, the key that collides with no other verb "`
> `"(E is reserved by README 3 for hold-breath)"), bPeekIsQ);`

So `E` is held in escrow by a green test. Building hiding must **retire that assertion**,
not work around it.

### 1.2 ⛔ Input counts — re-derived, and the two quoted figures mean different things

Re-derived against the current 1760-line `GNCharacter.cpp`:

| Quantity | Value | Where |
|---|---|---|
| Input actions created | **9** | `:219-226` (8) + `:261` `GNIA_Menu` |
| `EIC->BindAction` calls | **13** | `:689-693` (5), `:699-705` (7), `:708` (1) |
| `MapKey` **statements** | **12** | `:232,233,235,236,237,238,239,247,248,251,255,262` |
| Actual key bindings | **18** | see below |

**"9 actions" is authoritative and test-pinned** — `GNFearToolsTests.cpp:1667-1668`:

> `TestEqual(TEXT("the character declares exactly nine input actions"),`
> `    NumMapped, 9);`

**"13 BindAction" is correct** as a count of `EIC->BindAction` calls.

**The "19 key bindings" figure from another lane is wrong; it is 18.** `:230` is
`for (int32 i = 0; i < 4; ++i)` wrapping `:232`/`:233`, so those **two** statements
yield **eight** mappings (WASD 4 + arrows 4). The other ten statements are
loop-invariant → 1 each. `8 + 10 = 18`.

⛔ **And the project has already ruled this number out of scope on purpose.**
`GNFearToolsTests.cpp:1664-1666`:

> `// Nine actions, eleven keys before peek, twelve after: the guard is on ACTION`
> `// count rather than key count because Move and Look are multi-key by design`
> `// (WASD + arrows, Mouse2D + X + Y), so key count is not a stable number.`

The test *does* count them (`:1616 ++NumKeys`, printed at `:1661-1662`) but deliberately
does not assert. **So: 9 actions = stable and asserted; 12 MapKey statements = my count;
18 bindings = my count, and the project agrees it is not a stable number to quote.**

### 1.3 What stamina infrastructure exists — and it is **better than the design doc assumes**

Verified in `GNCharacter.h` (stable file):

| Quantity | Value | Cite |
|---|---|---|
| Sprint pool | **6.0 s** | `GNCharacter.h:734` `float SprintStaminaPool = 6.0f;` |
| Recovery | **12.0 s** | `GNCharacter.h:740` `float SprintStaminaRecovery = 12.0f;` |
| **Listen drain** | **0.35 /s** | `GNCharacter.h:788` `float ListenStaminaDrainRate = 0.35f;` |
| Resume fraction | 0.35 | `GNCharacter.h:1057` |
| Broadcast | 20 quantised steps | `GNCharacter.h:556` `void OnStaminaChanged(float Normalized);` |

⛔ **`GAMEPLAY_LOOP.md` §5.3 is out of date on the most important point for this lane.**
It proposes:

> `> **One pool. Sprint drains it at 1.0/s. Breath-hold drains it at 1.2/s. There is no`
> `> second bar, no second pool, and no new state.**` (`GAMEPLAY_LOOP.md:550`)

**A second non-sprint spend already ships.** `GNCharacter.cpp:459`:

> `Stamina = FMath::Max(0.0f, Stamina - DeltaSeconds * ListenStaminaDrainRate);`

and the reasoning at `:450` is literally *"pool, two claimants, and the tension is free."*
Recovery arbitrates between them at `:461-468`.

**Consequence: the architecture a breath-hold drain needs is already proven in shipped
code, by the verb the GDD lists immediately before it.** Breath-hold would be the *third*
drain on an existing pool, not the introduction of a second claimant. This materially
lowers the cost estimate in §6.

### 1.4 The noise seam a 3 m rule needs — **exists, and is public**

`GNCharacter.h:949`:
> `void MakeNoiseForAI(float Loudness, FVector Location);`

`GNCharacter.cpp:1696-1699`:
```cpp
void AGNCharacter::MakeNoiseForAI(float Loudness, FVector Location)
{
    UAISense_Hearing::ReportNoiseEvent(GetWorld(), Location, Loudness, this);
}
```

Two callers, both player actions: `:803` (jump/fall landing) and `:1605` (dying torch).
Plus the footstep path at `:1693`.

**Three noise emitters exist. All three are player actions. There is no breath emitter.**

⚠ **Verification obstacle:** `GNVerbDriverTests.cpp:395` and `:575` record that
`MakeNoiseForAI` *"has no log statement at all"*. A breath stimulus built on it would be
**unobservable in the log** — so it would need a log line added before it could be
proven. That is a real cost, not a rounding error.

---

## 2. What the GDD promises — quoted exactly, with corrected line numbers

⛔ **Four citations inside the project point at the wrong GDD lines.** The content they
quote is real; the pointers are stale, because `GDD.md` was extended and the prose moved.

| Citing line | Claims | What that GDD line actually is | Truth |
|---|---|---|---|
| `GNCharacter.h:512` | `GDD.md:43` reserves E for cover | audio voice-limit prose | **`GDD.md:92`** |
| `GNCharacter.h:23` | `GDD.md:28` hides you in bushes/gazebo/toilet/carousel | dawn-timer / `AudioMaxChannels` | **`GDD.md:77`** |
| `GNAudioPlayMap.h:83` | `HoldBreath … GDD.md:48` | VoxCPM2 voice provenance | **`GDD.md:92`** |
| `GAMEPLAY_LOOP.md:517` | `GDD.md:42` = the E rule | — | **`GDD.md:92`** |
| `GAMEPLAY_LOOP.md:573` | `GDD.md:27` names the park's hides | — | **`GDD.md:77`** |
| `GAMEPLAY_LOOP.md:512` | `GDD.md:168` = stamina↔breath | — | **`GDD.md:233`** |

### The four shelters — `GDD.md:77`

> `- **Фаза 1 — «Чёрный пруд» (парк, ночь, дождь).** Игнат должен пересечь ночной парк от`
> `остановки до дома бабушки. Дед уже вышел на свой обход. Укрытия: кусты, беседка, туалет,`
> `карусель.`

→ **кусты** (bushes), **беседка** (gazebo), **туалет** (toilet), **карусель** (carousel).

### The factory shelters — `GDD.md:78` (a promise no lane has raised)

> `Укрытия: под столами, в шкафах, за стеллажами.`

→ under tables, in lockers, behind shelving racks. **The hiding promise is not
park-only** — it spans two levels, and the factory list is a second, uncounted scope item.

### The verb itself — `GDD.md:92`, verbatim

> `4. **Укрытия (E):** кусты/шкаф/под столом. В укрытии дыхание Игната слышно Деду, если`
> `   тот в 3 м - зажми «задержать дыхание» (пробел), шкала воздуха.`

Five separable promises in one sentence: **the `E` verb** · **the four shelters** ·
**"in cover, my breathing is audible"** · **the 3 m radius** · **Space = hold breath**
· **an air bar**.

### ⛔ The fourth promise, which no lane has raised — `GDD.md:233`

> `- Стамина связана с дыханием (breath-hold система). Провал погони если Дед потерял`
> `  (дистанция + время).`

**"Stamina is tied to the breath-hold system."** This is the load-bearing coupling, and
it is the reason the air bar is not a second widget. It is cited by **nothing** in the
briefing I was given, and `GAMEPLAY_LOOP.md` reaches it only via a stale pointer
(`§5.1` quotes `GDD.md:168`).

### `ui_spec §2.5 item N-4` — the HUD half, `UI_SPEC.md:151`

> `⛔ **Dependency the UI lane does not own:** `bInHideVolume` **does not exist as a`
> `variable.** `GAMEPLAY_LOOP.md` §5.3 specifies it as a `HideVolume` box per`
> `bush/locker/table and defines the breath-hold drain condition from it. There is no`
> `HideVolume` actor and no `bInHideVolume` anywhere in `Source/`. **The hide-volume`
> `trigger is a gameplay-lane deliverable and this bar cannot be finished before it`
> `exists.**`

⛔ **This is independent corroboration of my §1 zero, from a different document and a
different lane.** And `UI_SPEC.md:503` names the key set: `**E** (cover) · **Space**
(hold breath)`. `UI_SPEC.md:546` files it as known-blocked: *"`bInHideVolume` /
`HideVolume` does not exist | gameplay lane | the breath skin of the stamina bar"*.

### Promise-vs-reality table

| # | GDD promise | Cite | Reality | Verdict |
|---|---|---|---|---|
| 1 | Four park shelters: bushes, gazebo, toilet, carousel | `GDD.md:77` | **2 of 4 exist** (gazebo, bushes); carousel exists as an open platform; **toilet does not exist at all** | ⛔ partial |
| 2 | Factory shelters: under tables, lockers, shelving | `GDD.md:78` | nothing authored | ⛔ not started |
| 3 | `E` = cover verb | `GDD.md:92`, `UI_SPEC.md:503` | **no `E` binding, no `GNIA_Interact`** — deliberately, and test-pinned to stay free | ⛔ absent by decision |
| 4 | Enter/exit cover | `GDD.md:92` | **no volume class, no `bInHideVolume`** — 0 in `Source/` | ⛔ absent |
| 5 | In cover, breathing is audible | `GDD.md:92` | no cover state, so nothing can be audible. `MakeNoiseForAI` seam exists | ⛔ absent (seam ✅) |
| 6 | 3 m exposure radius | `GDD.md:92` | pure constant; needs hearing alive (§3) | ⛔ absent |
| 7 | Space = hold breath | `GDD.md:92` | Space is **jump**. `bCanJump` disambiguation is `[PROPOSED]` only — `GAMEPLAY_LOOP.md:688-690` | ⛔ absent, **conflicts with jump** |
| 8 | Air bar («шкала воздуха») | `GDD.md:92` | `OnStaminaChanged` + `GetStaminaNormalized` exist; **the widget does not** | 🚧 seam ✅ |
| 9 | Stamina tied to breath-hold | `GDD.md:233` | ⛔ **already half-true** — stamina is tied to *listening* at 0.35/s | 🚧 closer than believed |
| 10 | Breath-hold audio cue | `GDD.md:48` (via `GNAudioPlayMap.h:83`) | `EGNBeatCue::HoldBreath` **exists and has ZERO fire sites**; resolves to `"none-no-player-breath-asset"` (`GNAudioPlayMap.cpp:487-488`) | ⛔ orphaned |

### ⛔ Row 10 is the *third* instance of a defect class this project already catalogued twice

`EGNBeatCue::HoldBreath` is declared (`GNAudioPlayMap.h:83`), registered
(`GNAudioPlayMap.cpp:153`), has a case in the SFX resolver (`:487`) — and **cannot ever
fire**. Only three cues are ever fired in the whole module:

```
GrandpaNightGameMode.cpp:2114:  UGNAudioPlayMap::FireBeat(EGNBeatCue::ChaseSurvived);
GrandpaNightGameMode.cpp:2126:  UGNAudioPlayMap::FireBeat(EGNBeatCue::DeathSilence);
GrandpaNightGameMode.cpp:2142:  UGNAudioPlayMap::FireBeat(EGNBeatCue::DawnWin);
```

This is the same species as the 4 orphaned MetaSounds and the uncalled Sequencers
(`8bd1597`). **Three orphaned things wearing the costume of finished work.**

---

## 3. Cost, dependency order, and the 3 m rule

### 3.1 ⛔ The brief's perception premise is STALE — the gate is fixed, but uncommitted

The briefing states the escalation ladder *"is dead at runtime right now:*
*`FAISenseAffiliationFilter` defaults all three `bDetect*` to false, so `GetAsFlags()` = 0"*.

**That describes `HEAD`. The fix is in the working tree.** `GNThreat.cpp:911-913`:

```cpp
HearingConfig->DetectionByAffiliation.bDetectEnemies = true;
HearingConfig->DetectionByAffiliation.bDetectNeutrals = true;
HearingConfig->DetectionByAffiliation.bDetectFriendlies = true;
```

and re-applied in `BeginPlay` at `:1382-1384`, with the reasoning at `:1373-1379`
(a Blueprint carrying the engine default would otherwise silently restore it).

⛔ **But `git blame` says:**

```
00000000 (Not Committed Yet 2026-10-04 20:16:15 +0500 911)  HearingConfig->DetectionByAffiliation.bDetectEnemies = true;
```

So the fix is **uncommitted, unbuilt, and has ZERO test coverage** — a module-wide scan
of every `*Tests.cpp` for `Affiliation|GetAsFlags|ShouldSenseTeam|bDetect` returns
**nothing**.

### 3.2 ⛔ And the engine's hearing pipeline is still unproven even with the fix

`GNThreatPerceptionTests.cpp:387-392` is the most honest sentence in the project about
this, and it is load-bearing for my verdict:

> `AddInfo(TEXT(`
> `    "SCOPE, so this is not overclaimed: the stimulus is SYNTHESISED. This proves "`
> `    "the loudness gate in OnPerceptionUpdated against live product values. It does "`
> `    "NOT exercise UAISense_Hearing's distance or occlusion pipeline, which is the "`
> `    "engine's. The perception pipeline is still unverified in this project, and "`
> `    "the honest statement of what is now covered is 'the gate', not 'the hearing'."));`

**So the dependency is a two-part gate, not one:**

1. the affiliation fix must be **committed, built, and exercised end-to-end**; and
2. `UAISense_Hearing`'s own distance/occlusion path must be **observed in PIE**.

**A "you are exposed at 3 m" rule cannot be verified until both land.** Not because the
rule is hard — the rule is one `if`. Because the rule's *entire observable behaviour* is
"Grandpa hears you", and nothing in this project has yet proven that Grandpa hears
**anything** through the engine's own pipeline.

### 3.3 Dependency order — strictly sequential, with one genuine fork

```
[0]  perception fix committed + built + PIE-verified   ← BLOCKS the 3 m rule
        │                                                 (no lane may skip this)
        ▼
[1]  HideVolume class (AGNHideVolume : ATriggerBox)
        │   • Begin/EndOverlap → bInHideVolume + bCanJump=false
        │   • GAMEPLAY_LOOP.md:688-690 option (iii): ONE boolean disambiguates
        │     Space=breath vs Space=jump. "zero cost, and it is already UE's idiom"
        │   • INDEPENDENT of [0]. Can be built and unit-tested blind.
        ▼
[2]  the "in cover" state  (bInHideVolume + IsInCover())
        │   • UI_SPEC.md:151 says the stamina bar's breath skin cannot be
        │     finished before this exists
        ▼
[3]  the 3 m exposure rule   ← STRICTLY BLOCKED by [0]
        │   MakeNoiseForAI(0.5f, ...) when in cover, not holding, ≤300 cm
        │   GAMEPLAY_LOOP.md:570; loudness 0.5 chosen to sit between
        │   StalkHearingThreshold 0.3 and ChargeHearingThreshold 0.75
        ▼
[4]  breath-hold + air bar  ← blocked by [2] for the bar, [3] for the tension
            drain 1.2/s on the EXISTING pool (see §1.3)
```

**Strictly sequential:** `E` → volume → state → 3 m rule → breath+bar.
**Independent:** `[0]` (perception) and `[1]` (volume class) do not depend on each other
and can proceed in parallel — but **`[3]` and everything below it waits on `[0]`.**

**Two honest deviations the design docs already propose, which would shrink the scope if
LO takes them:**
- `GAMEPLAY_LOOP.md:722`: *"Is the `E` key even needed? `[PROPOSED]` **no** — overlap-only.
  The GDD names E because it assumes a prompt; an automatic volume is fewer inputs and
  fewer ways to fail."* This **eliminates steps `[0]`→`E` binding entirely.**
- `GAMEPLAY_LOOP.md:690`: option (iii) needs **no new input asset**.

---

## 4. Is hiding outcome work, or scope beyond the objective?

⛔ **Beyond it. Unambiguously.**

The objective's outcome #5 asks for: threat navigation, listen/peek/flashlight-battery,
dawn timer, jumpscare/death, win/lose, menus, 2 chases, 3 cutscenes. **Hiding appears in
none of them.**

**The honest reading:** outcome #5's "jumpscare/death; win/lose" is about *terminal
states*, and both resolve today. The GDD's cover verb is a **survivability tool in the
middle of the night** — it changes how long a night *feels*, not whether it resolves. It
is a real and well-specified design promise (`GDD.md:77`, `:78`, `:92`, `:233`), it is
**not** an unnamed wish, and it is documented as blocked in three separate documents.

**But adding a core verb to a horror game is a design decision, not a task estimate.**
The cheapest *honest* thing is **not** a half-built mechanic — a stub that toggles a
flag and spends no tension is worse than no mechanic, and AGENTS.md §2.6 forbids TODO
stubs and untested paths in shipped content.

**Cheapest honest versions, in ascending cost:**

| Option | What ships | Cost | Honest framing |
|---|---|---|---|
| **A. Shelters as geometry only** | Gazebo is already an enterable interior (§5). Author the toilet. Zero verbs. | **geometry only, 0 code** | Does **not** claim to implement hiding. A player can stand in the gazebo; that is a *place*, not a *mechanic*. Ships no stub, breaks nothing, satisfies "the park has the shelters the GDD names." |
| **B. Hide + breath, overlap-only** | `[1]`→`[4]`, skipping the `E` binding per `GAMEPLAY_LOOP.md:722` | ~1 class + 1 bool + 1 drain branch + bar skin + 4–6 tests | The **smallest version that is a real mechanic** and not a stub. Still blocked on `[0]` for the 3 m tension to mean anything. |
| **C. Full, as written** | `E` + `GNIA_Interact` + volumes + 3 m + breath + bar + audio cue | all of B, plus retires `GNFearToolsTests.cpp:1655` | The GDD's literal reading. Costs a key escrow and a green test. |

**My recommendation: A now, B only if LO asks for it.** A costs nothing, breaks nothing,
and closes the most embarrassing part of the gap — *the GDD names a toilet that has never
existed*. B is a real system and should not be started speculatively at the end of a
session, because it cannot be finished (it waits on `[0]`).

---

## 5. The three shelters that do exist — and whether any is enterable

### 5.1 ⛔ The `gen_park_props.py` meshes: **10 authored, 0 imported — confirmed**

`gen_park_props.py:996-1005` writes exactly ten: `SM_ParkLampPost`, `SM_ParkGlobeLamp`,
`SM_ParkFencePost`, `SM_ParkFenceRun`, `SM_ParkBench`, `SM_ParkBin`, `SM_ParkBusStop`,
`SM_ParkMonumentBase`, `SM_ParkGate`, `SM_ParkKiosk`.

Checked by exact basename against all **643** `.uasset` files in `Content/`:

```
SM_ParkLampPost  ABSENT   SM_ParkBench  ABSENT   SM_ParkBusStop  ABSENT
SM_ParkGlobeLamp ABSENT   SM_ParkBin    ABSENT   SM_ParkMonumentBase ABSENT
SM_ParkFencePost ABSENT   SM_ParkGate   ABSENT   SM_ParkKiosk    ABSENT
SM_ParkFenceRun  ABSENT
SUMMARY present=0 absent=10
```

All ten `.obj` files exist in `_staging/geo/out/`. **10/10 absent from `Content/`.**

⛔ **A trap that will fool the next reader.** `Content/Art/Park/` *does* contain
`SM_Park_Bench.uasset` (79 164 B), `SM_Park_Bin.uasset` (193 310 B) and
`SM_Park_Lamp.uasset`. Those are the **Poly Haven / ambientCG modular sets**, named with an
underscore. The generator's outputs are named **without** one. **One underscore
separates "imported" from "never imported"** — and eyeballing a directory listing gives
the wrong answer. I made this exact misreading myself before checking programmatically.

### 5.2 The kiosk cannot substitute for the toilet — confirmed, on both counts

**(a) The opening is a serving hatch, not a door.** `gen_park_props.py:758-759`:

> `    HZ0, HZ1 = 104.0, 192.0      # serving hatch opening`
> `    HX0, HX1 = -62.0, 62.0`

A **124 × 88 cm** opening at **104–192 cm** height. The player's capsule is ~164 cm tall.
This is a counter hatch you talk through. The comment at `:751` says
*"wooden kiosk, corrugated awning, serving hatch"* — the generator never intended an
entrance.

**(b) 780 tris, exactly as briefed.** Measured from the `.obj`:
`SM_ParkKiosk.obj  vertices=2340  normals=0  faces(TRI)=780`.

**(c) The primitive set has no boolean subtract.** All 14 `Mesh` methods in
`gen_park_props.py` are **additive**: `tri`, `quad`, `box`, `frustum`, `disc`, `lathe`,
`tube`, `ring`, `star5`, `place`, `scroll`, `_merge`, `_unit_dir`, `anti_weld`
(`:81-921`). There is **no CSG, no carve, no void.**

⛔ **But be precise about what that does and does not forbid.** The kiosk's own hatch is
built by *construction* — `:768-771` hand-places four boxes (left of hatch, right of
hatch, over, under). **A person-sized doorway is therefore achievable by the same
technique.** What the primitive set forbids is subtracting an arbitrary void from a
complex lathe/tube form. So the honest statement is: *every opening must be authored as
explicit surrounding geometry, and there is no interior cavity to cut into* — not
"kiosk modifications are impossible."

### 5.3 The shelters, one by one

| GDD shelter | Exists? | Enterable? | Evidence |
|---|---|---|---|
| **кусты** (bushes) | ✅ **64 shrub actors** | ✅ yes, but weak | `SM_ParkShrub` ×34, `_ShrubB` ×11, `_ShrubA` ×10, `_ShrubC` ×6, `_ShrubD` ×3 — from `_staging/park_census.json` |
| **беседка** (gazebo) | ✅ `SM_Gazebo.uasset` **36 359 B** | ✅ **YES — genuinely** | see below |
| **карусель** (carousel) | ✅ `SM_Carousel.uasset` **77 409 B** | ⚠ open platform, not an interior | `gen_props.py:4-5` |
| **туалет** (toilet) | ⛔ **nothing** | — | no `.obj`, no `.uasset`, **0 occurrences** in the `.umap` byte scan |

**⛔ The gazebo is the good news, and it is better than the briefing assumed.**
`gen_props.py:3`: *"an octagonal pavilion: plinth, 8 columns, railing, hipped roof,
finial."* Read at the source (`gen_props.py:173-218`):

- `:175` `N = 8` — eight columns
- `:176` `R = 3.2` — **3.2 m** column-circle radius (`:11` confirms the file is in **metres**)
- `:185` `deck = 0.38` — a real floor at 0.38 m
- `:186` `col_top = 2.85` — 2.85 m of headroom
- `:195` railing at **1.05 m**, with balusters (`:202-209`)
- **NO WALLS AND NO PANELS. NONE.**

A 6.4 m open octagon with a floor, a roof, and a railing. **A 1.64 m capsule fits
comfortably.** It is already imported, already placed, and already at the correct scale —
`gn_levelgen_contract.py:98` lists it in `METER_SCALE_100_MESHES` alongside
`SM_Ground_Park_Geo` and `SM_ParkWall`, satisfying AGENTS.md §2.2.

**It is a ready-made hide volume that already exists.** The cheapest hiding work in this
entire project is placing one trigger box inside a gazebo that is already in the park.

⚠ **One caveat, stated because it is real:** the railing is only **1.05 m**, so a 1.64 m
capsule's head is above it. Mechanically irrelevant — `GNThreat.cpp:906-910` records that
sight is *deliberately unconfigured* (*"he hunts by sound and is nearly blind"*), so
nothing can see over it. Visually, a player will note they are not fully concealed.

⚠ **`GameplayParkTests.cpp:744-750` cuts against the park as cover,** and I am not going
to soften it:
> `the park is flat open ground where there is no cover to peek from - so the band`
> `has to be wide, not narrow.` / `with no geometry to peek from`

**That test's claim and `GDD.md:77`'s are in tension.** The park has 64 shrubs and a
gazebo; the test's own words say *"no geometry to peek from."* Reconciling them is a
level-design judgement, and **it is LO's.**

### 5.4 ⛔ Zero trigger volumes of any kind exist in the park

`_staging/park_census.json`, `by_class`, 314 actors:

```
StaticMeshActor 289 | PointLight 11 | AudioVolume 3 | PlayerStart 2
BP_Threat_C 1 | DirectionalLight 1 | ExponentialHeightFog 1 | NavMeshBoundsVolume 1
PostProcessVolume 1 | RecastNavMesh 1 | SkyAtmosphere 1 | SkyLight 1 | TargetPoint 1
```

**No `TriggerVolume`. No `BP_HideVolume`. No `BP_InteractVolume`. No `BP_BatteryPickup`.**
The only volumes are audio, nav, and post-process.

Independent confirmation from the `.umap` byte scan of `L_ParkNight.umap` (666 675 B —
matches AGENTS.md's re-measured figure exactly):

```
SM_Gazebo              3        HideVolume        0
SM_Carousel            3        BP_HideVolume     0
SM_ParkShrub           2        TriggerVolume     0
SM_Ground_Park_Geo     2        Toilet            0
SM_ParkKiosk           0        SM_ParkBench      0
```

⛔ **Caveat I must state, because this project has been burned by exactly this method:**
a byte scan finds strings in a package's **NAME TABLE**, which keeps every name ever
referenced. This is what made `bindings=1` falsely suggest camera-cut tracks in the
Sequencers (AGENTS.md §4). So these counts prove the names are **referenced**, not that
an actor instance sits at a specific transform. The **differential** is the useful part:
gazebo/carousel/shrub are referenced; kiosk/bench/gate/toilet/hide-volumes never are.

`UNVERIFIED`: exact actor transforms and counts for gazebo/carousel. The census does not
enumerate the 289 `StaticMeshActor` names, and per the briefing's own rule I did **not**
use `find_actors(name=…)` — it filters on LABEL, not actor name. (The census records
`label=StaticMeshActor_18`, which is that trap caught in the act.)

---

## 6. Ranked recommendation

Costs are **engineering hours**, excluding any build/editor time. Geometry is separate.
**LO's call is marked.**

| # | Option | Code | Geometry | Effect on horror pacing | Inside objective? |
|---|---|---|---|---|---|
| **1** | **Correct the docs.** Fix the 6 stale GDD pointers (§2) so the next reader stops chasing `:43`/`:48`/`:168`. Add `HoldBreath` to the orphan register beside the MetaSounds and the Sequencers. | **0.5 h** | 0 | none | ✅ **yes** — pure accuracy |
| **2** | **Author the toilet.** It is named in `GDD.md:77` and has never existed in any form. A shed-sized box with a door gap, built from the `box` primitive (which the kiosk proves sufficient). Import it. | ~0 h C++ | **1–2 h** | Fills a named hole; gives the park a second interior | 🚧 **borderline** — geometry the objective implies ("the park") but not named |
| **3** | **One hide volume on the gazebo**, `AGNHideVolume`, overlap-only, `bCanJump=false`, `bInHideVolume`. **No `E` binding, no breath, no bar** — per `GAMEPLAY_LOOP.md:722`, overlap-only. | **1.5–2 h** + 3 tests | 0 (gazebo exists) | **Real but modest.** Somewhere to stand. No tension without the 3 m rule | 🚧 **borderline** — a place, not a verb |
| **4** | **Commit + test the affiliation fix.** It is in the tree, uncommitted, with **zero** tests. | **1 h** + 2 tests | 0 | **None directly — and it unblocks everything.** Grandpa hearing *anything* is the foundation | ✅ **yes** — it is a real ladder bug |
| **5** | **Breath-hold + air bar.** Third drain on the existing pool (`ListenStaminaDrainRate` proves the pattern), `bCanJump` disambiguation (no new input asset), `OnStaminaChanged` skin. | **3–4 h** + 5 tests | 0 | **High.** The GDD's best idea: a shared pool makes hiding and running *compete* | ⛔ **beyond** |
| **6** | **The 3 m exposure rule.** One `if` + `MakeNoiseForAI(0.5f, …)` + **a log line it does not currently have**. | **1 h** + 2 tests | 0 | **The whole point.** Turns a hide into a decision | ⛔ **beyond, and blocked on #4** |
| **7** | **Full `E` verb + `GNIA_Interact`.** | 2 h + test retirement | 0 | low — the verb matters less than the rule | ⛔ **beyond, and LO's call** |

### ⚠ What is LO's decision, not a task estimate

1. **Whether hiding is in scope at all.** It is not in outcome #5's list. Everything in
   rows 5–7 is contingent on this one answer.
2. **Whether to spend `E`.** It is currently held in escrow by a **green test**
   (`GNFearToolsTests.cpp:1655`) and by two source comments. Taking it means deliberately
   retiring that assertion. `GAMEPLAY_LOOP.md:722` argues overlap-only is *better* — that
   is a design argument, not a fact.
3. **Whether one bar or two.** `GDD.md:233` says stamina is tied to breath, which implies
   **one** bar with two skins. `GDD.md:92` says «шкала воздуха», which reads like a second
   bar. **The GDD contradicts itself and the resolution is LO's.**
4. **Whether the park is cover.** `GDD.md:77` says four shelters;
   `GameplayParkTests.cpp:744` says *"no geometry to peek from"*. Both are in the repo.
5. **The 1.2/s breath drain.** `GAMEPLAY_LOOP.md:552` derives 5.0 s of hold and calls the
   number `[PROPOSED]`. It is a tuning choice with a design rationale attached, not a
   constant to copy.

---

## Verdict

1. **There is no hiding mechanic.** Not a stub, not a disabled one — zero implementation
   surface: no `E` binding, no interact action, no volume class, no cover state, no
   breath mechanic. The only `HideVolume` in the project is a comment saying it does not
   exist. **Independently corroborated** by `UI_SPEC.md:151`.

2. **The input counts, re-derived: 9 actions (test-pinned), 13 `BindAction`, 12 `MapKey`
   statements, 18 actual key bindings.** The other lane's 19 is off by one; the project's
   own test deliberately declines to assert on key count because *"key count is not a
   stable number."*

3. **The dependency is real but mis-stated in the briefing.** The affiliation gate is
   **already fixed in the working tree** — uncommitted, unbuilt, **zero tests**. So the
   blocker is not "the fix must be written"; it is "the fix must be committed, built and
   exercised end-to-end," *plus* `UAISense_Hearing`'s own pipeline, which
   `GNThreatPerceptionTests.cpp:387-392` states is still unverified. **Until both land,
   the 3 m rule cannot be verified — because its only observable behaviour is "Grandpa
   hears you," and nothing yet proves he hears anything.**

4. **Two findings that make this cheaper than the briefing implies:**
   - **Stamina is already a two-claimant pool** (`ListenStaminaDrainRate = 0.35`,
     `GNCharacter.h:788`). Breath-hold is the *third* drain on a proven pattern, not a new
     architecture. This is the single biggest cost reduction in the analysis.
   - **The gazebo is already an enterable interior** — floor, roof, 8 columns, no walls,
     imported, placed, correct scale. The cheapest hiding work in the project is one
     trigger box inside geometry that already ships.

5. **Hiding is a real, well-specified design promise** (`GDD.md:77`, `:78`, `:92`, and
   `:233` — the last one raised by no lane I was briefed on) **that is not in the
   objective's outcome #5.** It is scope beyond it.

6. **My recommendation: option 1 (docs, 0.5 h) and option 4 (commit + test the
   affiliation fix, 1 h) now — both inside the objective and both cheap. Then option 2
   (author the toilet) if a geometry pass is already running. Option 3 only if LO asks for
   a place to hide. Rows 5–7 should not start speculatively: they cannot be finished this
   session, and `AGENTS.md` §2.6 forbids shipping a stub.**

7. **Three orphaned things are already masquerading as finished work:**
   `EGNBeatCue::HoldBreath` (declared, registered, **zero** fire sites), the four
   MetaSounds, and the `StimuliSource` subobject (**zero** `RegisterPerceptionStimuliSource`
   calls — `GAMEPLAY_LOOP.md:733` calls this out and it is still true). Each should be
   filed as such rather than counted as progress.

### Verification limits of this lane

- **No build, no tests, no editor, no PIE.** Every runtime statement above is read from
  source or from an on-disk artefact, never observed live.
- `UNVERIFIED`: gazebo/carousel actor transforms and instance counts (census does not
  enumerate the 289 `StaticMeshActor` names; `find_actors(name=…)` was deliberately not
  used — it filters on LABEL).
- `UNVERIFIED`: shrub spatial clustering — the census records `loc` and `scale` as empty
  strings, so **whether any shrub clump is dense enough to hide in is unknown.**
- `UNVERIFIED`: whether the affiliation fix compiles. It is uncommitted and unbuilt.
- `GNCharacter.cpp` was edited mid-analysis; `.cpp` line numbers are valid for the
  **1760-line** version at mtime **20:15:39** and may drift again.
