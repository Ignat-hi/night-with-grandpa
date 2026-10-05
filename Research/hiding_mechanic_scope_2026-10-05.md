# Hiding mechanic — scope and cost, honestly sized

**Lane:** W5-5, read-only diagnosis. **Date:** 2026-10-05.
**Question asked:** what would it cost to ship hiding, and is it worth doing given it is
outside the 12 stated outcomes.
**Artifacts written:** this file only. No source, no asset, no level, no `.uasset`, no
`.umap` touched. No build, no editor, no tests run. **Nothing committed.**

> **This is not a fresh analysis.** `Research/hiding_mechanic_gap_2026-10-04.md` already
> sized this (629 lines, 2026-10-04). **I did not inherit a single line number from it.**
> Every citation below was re-derived by a command in this session, and where I disagree
> with it, or where the tree has moved since, I say so. See §0.3 and §8 for the deltas.

---

## 0. Instrument, and two traps I fell into myself

### 0.1 The instrument

All line counting and searching is
`[System.IO.File]::ReadAllLines($path, [Text.Encoding]::UTF8)` plus an explicit
`for($i…)` / `-match` loop. **Never** `Measure-Object -Line` (skips blank lines, so
`GDD.md:168` would not even have been reportable as blank). **Never**
`Select-String -AllMatches` (`.Matches` comes back empty on present text). Every file
read carried an explicit UTF-8 encoding because the default console codepage mangles
Cyrillic into `?` and would have made every GDD quote unreadable.

**Files and their state at read time:**

| File | Lines | mtime | git |
|---|---|---|---|
| `GDD.md` | **233** | 01.10.2026 13:44:07 | ` M` (modified in tree) |
| `Source/GrandpaNight/Character/GNCharacter.cpp` | **1760** | 04.10.2026 20:15:39 | clean |
| `Source/GrandpaNight/Character/GNCharacter.h` | **1120** | 02.10.2026 10:58:53 | clean |
| `Source/GrandpaNight/GrandpaNightGameMode.cpp` | **2517** | 05.10.2026 00:21:35 | clean |
| `Source/GrandpaNight/GNThreat.cpp` | **2206** | 04.10.2026 20:14:58 | clean |
| `Source/GrandpaNight/GNAudioPlayMap.cpp` | — | — | clean |
| `_staging/build/author_audio_zones.py` | **5651** | — | clean |
| `docs/topic/horror-mechanics.md` | **194** | 03.10.2026 03:50:12 | clean |
| `Research/GAMEPLAY_LOOP.md` | **1086** | — | clean |
| `Research/UI_SPEC.md` | **565** | — | clean |
| `_staging/geo/gen_props.py` | **341** | — | — |
| `_staging/park_census.json` | 23 617 B | 01.10.2026 18:08:39 | — |
| Source `.h`/`.cpp` under `Source/GrandpaNight` | **76 files** | — | — |
| Test files under `Source/GrandpaNight/Tests` | **26 files** | — | — |

### 0.2 ⛔ Trap 1 — I produced a phantom from a substring match, and caught it

My first scan for `EKeys::E` used `[regex]::Escape('EKeys::E')`, which matches **inside**
`EKeys::Escape`. It returned **1 hit at `GNCharacter.cpp:262`**, which reads as evidence
that *E is bound*.

It is not. `GNCharacter.cpp:262` is `IMC->MapKey(MenuAction, EKeys::Escape);`.

I re-ran with `EKeys::\w+` tokenisation and counted **exactly**:

```
BARE 'EKeys::E' count = 0 ; other EKeys:: tokens = 18
```

All 18 tokens: `W S A D Up Down Left Right Mouse2D MouseX MouseY F LeftControl Q C
LeftShift SpaceBar Escape`. **This is the exact species AGENTS.md §2.4 catalogues as a
phantom string**, and I built one in the first thirty seconds. The prior lane reported 0
for the right number and, I suspect, the same uncomfortable reason.

### 0.3 Trap 2 — a bare substring scan also inflates call-site counts

A plain `MakeNoiseForAI` grep returned **12 hits** across the module. Constrained to
`MakeNoiseForAI\s*\(` the real count is **4**: two call sites
(`GNCharacter.cpp:803`, `:1605`), one declaration (`GNCharacter.h:949`), one definition
(`GNCharacter.cpp:1696`). The other eight were comments and a header doc string. **Any
"callers" count from an unconstrained grep in this project is wrong.**

---

## 1. The specified behaviour, quoted exactly

### 1.1 The verb — `GDD.md:92`, verbatim

```
4. **Укрытия (E):** кусты/шкаф/под столом. В укрытии дыхание Игната слышно Деду, если
   тот в 3 м - зажми «задержать дыхание» (пробел), шкала воздуха.
```

*(Cover (E): bushes/locker/under a table. In cover, Ignat's breathing is audible to
Grandpa if he is within 3 m — hold "hold breath" (Space), air meter.)*

**Six separable promises in one sentence.** `E` verb · the shelter list · *breathing is
audible in cover* · the **3 m** radius · **Space** = hold breath · an **air bar**.

### 1.2 The shelters — `GDD.md:77` (park) and `GDD.md:78` (factory), verbatim

```
GDD.md:77: … Укрытия: кусты, беседка, туалет, карусель.
GDD.md:78: … Укрытия: под столами, в шкафах, за стеллажами.
```

Park: **кусты** (bushes), **беседка** (gazebo), **туалет** (toilet), **карусель**
(carousel).
Factory: **под столами** (under tables), **в шкафах** (in lockers), **за стеллажами**
(behind shelving racks).

⛔ **The factory list makes this a two-level promise.** Nobody briefs hiding as park-only.
`GDD.md:78` also says the factory's tactic is *"less movement, more **standing still and
listening**, then lunges"* — hiding is that phase's *primary* verb, not a garnish.

### 1.3 The fifth promise — `GDD.md:233`, verbatim, and it is the load-bearing one

```
- Стамина связана с дыханием (breath-hold система). Провал погони если Дед потерял
  (дистанция + время).
```

*"Stamina is tied to the breath-hold system."* This is why the air bar is not a second
widget. It is a **coupling** claim, and it is the only line in the GDD that explains why
the stamina pool is interesting at all.

### 1.4 The full breath-hold design — `Research/GAMEPLAY_LOOP.md` §5

This document is the actual design authority for the mechanic, and it is thorough.
`GAMEPLAY_LOOP.md:550`, verbatim:

> **One pool. Sprint drains it at 1.0/s. Breath-hold drains it at 1.2/s. There is no
> second bar, no second pool, and no new state.**

`GAMEPLAY_LOOP.md:568-570` — the drain condition, marked `[PROPOSED]`:

> breath-hold costs 1.2/s  iff  bBreathHeld  AND  bInHideVolume  AND  DistToGrandpa <= 300 cm

`GAMEPLAY_LOOP.md:577-579` — the two effects that make it a *decision* rather than a
pause:

> 1. **While NOT breath-holding, inside a hide volume, within 300 cm → he hears you.**
>    Loudness `[PROPOSED] 0.5` (just under `ChargeHearingThreshold` 0.75, over
>    `StalkHearingThreshold` 0.3 — i.e. it *stalks* you, it does not charge you). This is
>    what makes breath-hold a decision rather than a free pause. `NOT IN GDD` beyond
>    "слышно".
> 2. **Forced exhale on failure:** letting the meter empty forces a **2.0 s** loud
>    recovery breath at loudness `[PROPOSED] 1.0**. `NOT IN GDD`. `[PROPOSED]` — it is
>    the only thing that stops "hold forever" being dominant, and it costs 2 s of the
>    12 s recovery, so the loop closes.

`GAMEPLAY_LOOP.md:562` derives the 5.0 s budget from the 1.2 rate against the 6 s pool,
and notes it reconciles `LEVELS_TOWER_HOMEDAWN_SPEC.md` §2.7.4's "out of thin air" 5.0 s.

`Research/UI_SPEC.md:133` adopts it **unchanged**:

> **Purpose:** the single shared stamina/air pool. `GAMEPLAY_LOOP.md` §5.3 is the
> reconciliation and I adopt it unchanged: **one pool, sprint drains 1.0/s, breath-hold
> drains 1.2/s, no second bar, no second widget.**

⛔ **Two independent design documents converge on one bar with two skins, and neither is
the GDD.** The GDD still says «шкала воздуха» (an air meter, `GDD.md:92`) and «стамина
связана с дыханием» (`GDD.md:233`) with nothing joining them. See §5, C3.

### 1.5 What `docs/topic/horror-mechanics.md` says

Correctly, and it is the *only* one of the four project docs that flags the gap as
missing:

- `:79` — the controls table's `E` row is struck through: `~~hide / hold breath~~` …
  `❌ no code, no binding`
- `:183` — `❌ The hiding verb (`E`) that the GDD's core mechanic depends on`
- `:18-19` — §2's phase table restates both shelter lists, sourced to the GDD

⚠ But `:40` and `:103` are **wrong about the pool**, and they are wrong in the way that
matters here. See §5, C4.

---

## 2. The stamina implementation, verified from source

### 2.1 There is exactly one stamina variable, and it is private

Module-wide scan of all **76** `.h`/`.cpp` files for any write to `Stamina`:

```
GNCharacter.cpp:305   Stamina = SprintStaminaPool;                                    // BeginPlay fill
GNCharacter.cpp:417   Stamina = FMath::Max(0.0f, Stamina - DeltaSeconds);               // SPRINT DRAIN
GNCharacter.cpp:459   Stamina = FMath::Max(0.0f, Stamina - DeltaSeconds * ListenStaminaDrainRate);  // LISTEN DRAIN
GNCharacter.cpp:467   Stamina = FMath::Min(SprintStaminaPool, Stamina + DeltaSeconds * RecoveryRate); // RECOVERY
GNCharacter.cpp:1174  Stamina = FMath::Clamp(PreviousNormalized * NewPool, 0.0f, NewPool);          // profile rescale
GNCharacter.cpp:1179  Stamina = SprintStaminaPool;                                    // RefillSprintStamina
```

**Six writes. All six inside `AGNCharacter`.** The member is declared once:
`GNCharacter.h:1061` `float Stamina = 0.0f;`. No GameMode, no Threat, no verb driver
touches it. **A third claimant is therefore a four-line change, not an architecture.**

### 2.2 The two claimants, named and quoted

**Claimant 1 — sprint, 1.0 units/s.** `GNCharacter.cpp:413-417`:

```cpp
	if (bSprintActive)
	{
		// One stamina unit is one second of sprint, so the pool reads
		// directly in seconds and needs no separate drain rate.
		Stamina = FMath::Max(0.0f, Stamina - DeltaSeconds);
```

**Claimant 2 — listen, 0.35 units/s.** `GNCharacter.cpp:443-459`:

```cpp
	else if (bListening)
	{
		// LISTENING SPENDS THE SPRINT POOL. That is the whole point of pricing
		// the two abilities against different resources: listening is free of the
		// torch, so the only thing it can cost is your escape reserve, and every
		// second spent with your eyes shut is a second of the chase bar you will
		// not have later. No second bar, no second widget (ui_spec §4.4) — one
		// pool, two claimants, and the tension is free.
		…
		Stamina = FMath::Max(0.0f, Stamina - DeltaSeconds * ListenStaminaDrainRate);
```

**The arbiter is one `if / else if / else`.** `GNCharacter.cpp:461-468`:

```cpp
	else
	{
		// Recovery runs whenever neither sprint nor listening is. …
		const float RecoveryRate = SprintStaminaPool / FMath::Max(SprintStaminaRecovery, KINDA_SMALL_NUMBER);
		Stamina = FMath::Min(SprintStaminaPool, Stamina + DeltaSeconds * RecoveryRate);
	}
```

⚠ **And that shape is a trap for the implementer.** `bSprintActive` is tested *first*. A
character that is sprinting **and** holding breath gets **no breath drain at all**, and
vice-versa a listen **and** breath-hold gets no breath drain. Hiding is by definition
*not* sprinting, so the default case happens to be correct — but only by accident, and
nothing in the code says so. A third `else if` must be added *in the right position*, and
the comment at `:404` will need rewriting (see §5, C1).

### 2.3 The numbers, re-derived

| Quantity | Value | Cite |
|---|---|---|
| `SprintStaminaPool` | **6.0** | `GNCharacter.h:734` |
| `SprintStaminaRecovery` | **12.0** | `GNCharacter.h:740` |
| `ListenStaminaDrainRate` | **0.35** | `GNCharacter.h:788` |
| `SprintResumeStaminaFraction` | **0.35** | `GNCharacter.h:1057` |
| `bStaminaExhausted` latch | trips at 0, clears at `Pool × 0.35` | `GNCharacter.cpp:389-396`, `:437-441` |
| Broadcast | `OnStaminaChanged(Normalized)`, 20 quantised steps | `GNCharacter.cpp:488-492`; decl `GNCharacter.h:556` |
| `OnStaminaChanged` **consumers** | **ZERO** | see below |

**Per-chase-beat profiles** are set in the GameMode constructor, `GameMode.cpp:140-158`:

```
GameMode.cpp:146  Yard.StaminaPoolSeconds  = 6.0f;   :147  Yard.StaminaRecoverySeconds  = 12.0f;
GameMode.cpp:157  Tower.StaminaPoolSeconds = 8.0f;   :158  Tower.StaminaRecoverySeconds = 10.0f;
```

applied at `GameMode.cpp:1757-1758` (profile **then** refill, deliberately — the comment
at `:1752-1756` explains why: entering CHASE_2 with 2 s of a 6 s pool must not leave you
navigating a tower on a third of a bar).

⛔ **This is a real interaction a breath-hold implementer must handle.** If breath-hold
drains the same pool, then **the pool's size is not a constant** — it is 6.0 outside a
chase, 6.0 in CHASE_1, 8.0 in CHASE_2. `GAMEPLAY_LOOP.md`'s "5.0 s of breath from a full
pool" is therefore only true when the pool is 6.0. In CHASE_2 it is 8.0 / 1.2 = **6.7 s**.
Either that is fine (and the spec should say so) or the breath budget needs its own
constant. **Nobody has written this down.**

### 2.4 ⛔ `OnStaminaChanged` has no consumer — there is no HUD at all

Constrained scan for `OnStaminaChanged` across the module returns **4** hits:
`GNCharacter.cpp:492` (the call), `GNCharacter.h:556` (the declaration),
`GNCharacter.h:1063` (a comment), `GNUIStatics.h:124` (**inside a doc comment** — read
it, `:118-126` is a `/** … */` block). **Zero bindings, zero widgets, zero Blueprints.**

Every `UUserWidget` subclass in the project:

```
GNLoadingScreen.h:418   UGNLoadingScreen : public UUserWidget
GNMenuWidget.h:324      UGNMenuRowWidget : public UUserWidget
GNMenuWidget.h:535      UGNMenuWidget : public UUserWidget
GNNitCalibration.h:570  UGNNitCalibrationWidget : public UUserWidget
GNSubtitleWidget.h:105  UGNSubtitleWidget : public UUserWidget
```

**Five widgets, and only one of them is in-game HUD.** There is no `WBP_HUD`, no
`WBP_StaminaBar`, no `WBP_NightClock`, no `WBP_FlashlightBattery`, no
`WBP_ListenVignette`. A `*.uasset` glob for `WBP|HUD|Stamina` in `Content/` returns 17
files, **all false positives** on `Bark`, `Barrel`, `barrier`.

**So "add a breath skin to the stamina bar" means building the entire HUD from zero.**
The skin is not the cost; the bar is. `GDD.md:189` already lists this as its own gap:

> `6. ⬜ UI: часы ночи, шкала дыхания, батарея фонара — **не построены.**`

### 2.5 ⛔ The hiding surface is genuinely zero — module-wide, 76 files

| Needle | Hits | What they are |
|---|---|---|
| `HideVolume` | **3** | all comments: `GNCharacter.cpp:102`, `GNCharacter.h:139`, `GNCharacter.h:514` |
| `GNIA_Interact` | **2** | both comments: `GNCharacter.cpp:103`, `GNCharacter.h:513` |
| `bInHideVolume` | **0** | — |
| `bBreathHeld` / `BreathHold` | **0** / **0** | — |
| `bHiding` / `EnterCover` / `HideActor` | **0** each | — |
| `bInCover` / `InCover` | **0** / **0** | — |
| `InteractVolume` / `CoverVolume` / `AirBar` | **0** each | — |
| bare `EKeys::E` | **0** | §0.2 |
| `EGNBeatCue::HoldBreath` fire sites | **0** | see §3.4 |

ⓘ **The three `HideVolume` mentions are all a comment saying it does not exist.**
`GNCharacter.h:138-141`, verbatim:

> `GDD.md:167: «прыгает по настилам» — the decking jumps the Tower is built`
> `around. SpaceBar, which GAMEPLAY_LOOP.md §6.5 reserves for breath-hold`
> `*inside a HideVolume*; that volume does not exist yet, so Space is free`
> `and a later breath-hold binding must defer to bCanJump the way §6.5`
> `option iii describes.`

⛔ Note it cites **`GDD.md:167`**, which is a line in the **FLAC format table**. The tower
chase is `GDD.md:232`. `GNCharacter.cpp:109` repeats the same wrong pointer.

### 2.6 The gazebo — verified as an enterable interior, from the generator

`_staging/geo/gen_props.py`, read at source. Units confirmed at `:11`:
*"Right-handed, Y up, **metres**, origin at the footprint centre on the deck plane."*

```python
gen_props.py:3    SM_Gazebo   -> an octagonal pavilion: plinth, 8 columns, railing, hipped roof, finial.
gen_props.py:175     N = 8
gen_props.py:176     R = 3.2                      # column circle radius
gen_props.py:177     plinth = 3.75
gen_props.py:183     m.disc((0, 0.38, 0), R + 0.30, N, "Stone", up=True)
gen_props.py:185     deck = 0.38
gen_props.py:186     col_top = 2.85
gen_props.py:195     for lvl, rr in ((1.05, 0.035), (deck + 0.42, 0.045)):
gen_props.py:217     m.tube((0, eave_y + 0.10, 0), (0, apex, 0), eave_r, 0.06, N, "Roof", caps=False)
```

Read line by line through the whole function (`:173-220`), the parts authored are: a
two-course octagonal plinth, a deck disc, **8 columns** with capitals, a **railing at
1.05 m** (top rail + bottom rail + 32 balusters), a hipped roof (soffit disc, eave band,
cone) and a finial. **There is no wall, no panel, no infill, no enclosure of any kind.**

Measured consequence at actor scale 100 (per AGENTS.md §2.2 rule 2, the park's four
metre-authored meshes sit at scale 100):

| | metres | UE units |
|---|---|---|
| column circle radius | 3.2 | 320 |
| floor disc radius (`R + 0.30`) | 3.5 | 350 |
| clear floor span | 7.0 | **700** |
| deck height above ground | 0.38 | **38** |
| headroom (`col_top − deck`) | 2.47 | 247 |
| railing height above ground | 1.05 | 105 |
| roof apex above ground | 4.54 | 454 |

**The player's capsule is r 34 / h 164** (`GNCharacter.cpp:43`
`InitCapsuleSize(34.0f, 82.0f)`). A 700 cm floor holds a 164 cm capsule nine times over,
with 247 cm of headroom. **The 38 cm deck step is the only thing that could stop the
player walking in.**

⚠ **`MaxStepHeight` is `UNVERIFIED`.** `GNCharacter.cpp` never assigns it
(constrained grep for `MaxStepHeight` → 0 hits), so it is the engine default, and the
engine source is not on this machine (§3.2 of the prior lane records the same gap for
`FallbackAgentRadius`). UE's `UCharacterMovementComponent` default is 45 cm, which would
clear 38 cm — **but I could not prove it here, and a 7 cm miss turns the gazebo into a
ledge the player cannot climb.** This must be measured before the volume is placed, not
assumed. One line of a headless test settles it.

⚠ **The railing is 1.05 m and the capsule is 1.64 m**, so a standing player's head is
above it. Mechanically irrelevant — `GNThreat.cpp` records sight as deliberately
unconfigured (*"he hunts by sound and is nearly blind"*, prior lane's reading; I did not
re-derive that line and mark it **UNVERIFIED**) — but a player will see they are not
fully concealed, and for a hiding spot that is a *presentation* problem, not a mechanic
one.

### 2.7 ⛔ Zero trigger volumes of any kind exist in the park

`_staging/park_census.json`, 23 617 B, `actor_count = 314`,
`map_confirm = {@{editor_world=L_ParkNight; get_current_level_name=L_ParkNight}}`.
`by_class`, complete:

```
StaticMeshActor 289 | PointLight 11 | AudioVolume 3 | PlayerStart 2
BP_Threat_C 1 | DirectionalLight 1 | ExponentialHeightFog 1 | NavMeshBoundsVolume 1
PostProcessVolume 1 | RecastNavMesh 1 | SkyAtmosphere 1 | SkyLight 1 | TargetPoint 1
```

A key-name filter for `olume|rigger|Hide|Cover` returns exactly `AudioVolume`,
`NavMeshBoundsVolume`, `PostProcessVolume`. **No trigger of any class. Independently
reproduced by me from the file on disk.**

Vegetation, 153 total, grouped by mesh name:

```
SM_ParkShrub 34 | SM_ParkTree_Decid 15 | SM_ParkTree_Broad 14 | SM_ParkFir 14
SM_Park_ShrubB 11 | SM_Park_ShrubA 10 | SM_ParkSpruce_Trunk 7 | SM_ParkSpruce_Canopy 7
SM_Park_Weeds 6 | SM_Park_ShrubC 6 | SM_Park_GrassB 6 | PH_dead_tree_trunk 4
SM_ParkTree_Broad2 3 | SM_ParkPine_Canopy 3 | SM_ParkPine_Trunk 3 | SM_fern_02 3
SM_Park_ShrubD 3 | SM_grass_medium_01 2 | SM_dry_branches_medium_01 2
```

**Shrubs total 34 + 11 + 10 + 6 + 3 = 64.** So of `GDD.md:77`'s four park shelters:
gazebo ✅ (verified §2.6), bushes ✅ ×64, carousel — `SM_Carousel.uasset` exists but is an
open platform, **toilet ⛔ does not exist in any form.** A `Get-ChildItem -Recurse
-Include "*Toilet*"` over the whole of `E:\GNight` returns **zero files**. It is not
un-imported; it was never authored.

⚠ **The census records `loc` and `scale` as empty arrays** (sample record:
`{"class":"StaticMeshActor","label":"StaticMeshActor_18","loc":[],"mesh":"SM_fern_02","scale":[]}`).
So **whether any shrub clump is dense enough to hide in is `UNVERIFIED`**, and so are the
gazebo's actor transform and instance count. Per AGENTS.md §2.5 I did **not** use
`find_actors(name=…)` — it filters on LABEL, which is why this census records
`label=StaticMeshActor_18`.

### 2.8 ⛔⛔ The gazebo is already the park's authored "shelter" — in audio. This is the strongest single argument for the feature.

`_staging/build/author_audio_zones.py:1363-1366`, the `PZ_Gazebo` zone's own note,
**verbatim**:

> `Standing under the gazebo roof on a wet night is the one place in the park`
> `where the rain changes pitch. ExteriorLPF 7 kHz is the audible shelter: the`
> `droplets above you lose their top end because there is a roof between you and`
> `the sky. Priority 1.0 so it wins against PZ_Open_Ground on overlap.`

`author_audio_zones.py:1359-1362`: `name="PZ_Gazebo"`, `z=(0.0, 340.0)`,
`reverb="RE_GN_Park_Gazebo"`, `volume=0.55`, `priority=1.0`, `exterior_lpf=7000.0`.
`Content\Audio\Reverb\RE_GN_Park_Gazebo.uasset` exists (1 645 B), and
`GameplayHomeTests.cpp:1791` **pins** `{ "RE_GN_Park_Gazebo", "L_ParkNight" }` as
one of nine reverb-to-level rows.

**Someone has already designed and built the half of this mechanic you can hear.** The
project's own words call the gazebo *"the audible shelter"* — a place where the rain
changes pitch because a roof is between you and the sky. `GDD.md:92`'s hiding verb is the
half you can *see*: the rain is muffled, and you still have nowhere to be.

⓰ **And the carousel is already sheltered too** — `author_audio_zones.py:1367-1372`
gives `PZ_Carousel` the **same** reverb asset, `z=(0.0, 420.0)`, with the note *"Same
acoustic as the gazebo (a canopy is a roof) but kept as its own zone so the carousel can
be re-tuned later without touching the gazebo."* **So two of `GDD.md:77`'s four park
shelters already have authored, named, tuned acoustic treatment as shelter-like spaces.**
The audio lane got there first.

⛔ **But a reverb rect is NOT a hide volume, and this is a trap for whoever builds it.**
`author_audio_zones.py:1045`:

```
PARK_GAZEBO   = ((-1500.0, 1500.0), (-1500.0, 1500.0))    # local footprint, verified in preflight
PARK_CAROUSEL = ((-1000.0, 1000.0), (-1000.0, 1000.0))
```

That is a **3 000 × 3 000 cm** zone, against a measured gazebo floor span of **700 cm**
(§2.6). The zone is roughly **4.3× the geometry it names**, and the comment's "verified in
preflight" refers to the *audio* preflight, not to the mesh. **If the hide volume is sized
from the reverb rect, the player is "in cover" from ~11 m away from the gazebo** — which
would make the mechanic both free and meaningless. **The hide volume must be sized from
`gen_props.py:173-220`, not from the audio table.**

### 2.9 The visibility-based hiding surface is also zero — checked, not assumed

| Needle | Hits | What |
|---|---|---|
| `SetHidden` | **0** | — |
| `bHidden` | **0** | — |
| `BlendMode` | **0** | — |
| `SetActorHiddenInGame` | **3** | `GNThreat.cpp:1416` = `SetThreatEnabled(bool)`'s own body, plus `:1518` and `GameMode.cpp:894`, which are **comments describing that same call** |

⓰ **The three `SetActorHiddenInGame` hits are not a hiding system.** `GNThreat.cpp:1413-1418`
is the whole of it — `bEnabled = bInEnabled; SetActorHiddenInGame(!bEnabled);` — and
`:1518` / `GameMode.cpp:894` are prose tracing
`FinishNight(false) → SetThreatEnabled(false) → SetActorHiddenInGame(true)`.
**Hiding Grandpa when the night ends is not hiding the player in cover**, and there is no
other route by which the player could become invisible. My §2.5 table is complete.

---

## 3. What already exists to build on (this is the good news, and it is real)

### 3.1 The noise seam — public, two callers, and it needs a log line

`GNCharacter.h:949` `void MakeNoiseForAI(float Loudness, FVector Location);`
`GNCharacter.cpp:1696-1699`:

```cpp
void AGNCharacter::MakeNoiseForAI(float Loudness, FVector Location)
{
	UAISense_Hearing::ReportNoiseEvent(GetWorld(), Location, Loudness, this);
}
```

**Callers: exactly two.** `GNCharacter.cpp:803` (landing, `LandingNoiseLoudness` 0.9)
and `GNCharacter.cpp:1605` (dying torch, `DyingFlashlightNoiseLoudness` 0.35). Both are
player actions. **There is no breath emitter.**

⛔ **`MakeNoiseForAI` has no log statement, and neither call site logs one.** A breath
stimulus built on it would be invisible in the log.
✅ **But the pattern to copy already exists**, four lines, in the footstep emitter
`GNCharacter.cpp:1681-1690`:

```cpp
	UE_LOG(LogGNLog, Log, TEXT("[GNLog] chase noise gait=%s loudness=%.4f sprintMult=%.2f"),
		bSprintActive ? TEXT("sprint") : (IsCrouched() ? TEXT("crouch") : TEXT("walk")), Loudness, SprintNoiseLoudnessMultiplier);
```

### 3.2 The loudness ladder — and it breaks the proposed breath number

Every loudness constant, and where it is applied:

| Stimulus | Loudness | Cite | vs Stalk 0.30 / Charge 0.75 |
|---|---|---|---|
| Crouched footstep | **0.2475** | `GNCharacter.cpp:1213-1214`, `:1627-1628` (`0.55 × 0.45`) | below both → silent |
| Dying flashlight | **0.35** | `GNCharacter.h:703` | Stalk only ✓ (comment `:1600-1601`) |
| **Breathing in cover** | **0.5 `[PROPOSED]`** | `GAMEPLAY_LOOP.md:578` | Stalk only |
| Walking footstep | **0.55** | `GNCharacter.h:1079` | Stalk only |
| Landing | **0.9** | `GNCharacter.h:1104` | **Charge** ✓ |

Thresholds: `GNThreat.h:51` `StalkHearingThreshold = 0.3f`;
`GNThreat.h:67` `ChargeHearingThreshold = 0.75f`.

⛔⛔ **This is my most useful finding, and it is arithmetic, not opinion.**

`GAMEPLAY_LOOP.md:578`'s proposed breathing loudness of **0.5** is **0.05 QUIETER than
an ordinary walking footstep (0.55)**. So under the spec as written, **standing still in
cover and breathing loudly makes Grandpa *less* likely to come than simply walking across
the park.** The GDD's dramatic beat — *hide, and he can hear you breathing* — would be
**weaker than the act of pacing around.** A number chosen to sit "just under 0.75, over
0.3" satisfies its stated constraint and silently fails the intent, because it was never
compared against the footstep ladder.

If breathing must matter more than walking, it needs to sit **above 0.55** and still
below 0.75 — e.g. 0.6–0.7. That is a one-token change to a `[PROPOSED]` constant, and
**nobody has to write it down for it to be wrong.**

⚠ **A numeric collision to watch for while editing:** `DyingFlashlightNoiseLoudness`
(`GNCharacter.h:703`) and `ListenStaminaDrainRate` (`GNCharacter.h:788`) are **both
`0.35f`** with unrelated units. A grep for `0.35f` in this header returns two
unrelated meanings.

### 3.3 The perception gate — the ladder is now committed, the pipeline is still unproven

**The affiliation fix is now COMMITTED**, which is a real change since the prior lane:

```
993471b The ladder was dead because a struct member nobody set defaults to false
git blame -L 911,913 → 993471b4 (Ignat 2026-10-04 911/912/913)
```

Present at `GNThreat.cpp:911-913` (constructor) and re-applied in `BeginPlay` at
`:1382-1384`.

⛔ **But the engine's own hearing path has still never been observed**, and the project
says so in its own words. `GNThreatPerceptionTests.cpp:387-392`, verbatim:

> `SCOPE, so this is not overclaimed: the stimulus is SYNTHESISED. This proves`
> `the loudness gate in OnPerceptionUpdated against live product values. It does`
> `NOT exercise UAISense_Hearing's distance or occlusion pipeline, which is the`
> `engine's. The perception pipeline is still unverified in this project, and`
> `the honest statement of what is now covered is 'the gate', not 'the hearing'.`

**This splits the verification burden, and the split matters for sizing:**
- "a 0.5-loudness event was emitted at the player's position" — provable headless, by a
  test plus the one log line of §3.1.
- "Grandpa actually changed state because of it, at 3 m and not at 4 m" — **requires the
  engine's distance/occlusion pipeline, which nothing in this project has observed.**

So the *cheap* part of the 3 m rule is cheap, and the part that makes it a *rule* is not
yet reachable.

### 3.4 ⛔ A fourth orphaned thing, wearing the costume of a finished feature

`EGNBeatCue::HoldBreath` is **declared, registered, resolvable, and un-fireable.**

- Declared: `GNAudioPlayMap.h:83` `HoldBreath, /**< Cover + hold breath. GDD.md:48. */`
- Registered with **no asset**: `GNAudioPlayMap.cpp:153-154` — `NAME_None` in every slot
- Resolves to a null: `GNAudioPlayMap.cpp:487-488` —
  `SfxResult = TEXT("none-no-player-breath-asset(Stinger_Whisper is Grandpa's)");`
- **Fire sites: 0.** The complete set of `FireBeat(EGNBeatCue::…)` call sites in the
  module, regex-constrained, is **three**, all in the GameMode:

```
GrandpaNightGameMode.cpp:2360   FireBeat(EGNBeatCue::ChaseSurvived);
GrandpaNightGameMode.cpp:2372   FireBeat(EGNBeatCue::DeathSilence);
GrandpaNightGameMode.cpp:2388   FireBeat(EGNBeatCue::DawnWin);
```

And the comment at `GNAudioPlayMap.cpp:150-152` is candid about why:
*"to NAME_None rather than to Stinger_Whisper, because playing the antagonist's breath
as the protagonist's held breath would be worse than silence."*

**So the breath SFX is a deliberate hole, not an oversight — but the enum member, its
registration and its resolver row all read as shipped work.** Same species as the four
orphaned `MS_GN_*` MetaSounds and the Sequencers that had no caller until `8bd1597`.
⛔ **There is no player-breath asset on disk**, so the cue stays a null even after the
mechanic exists.

### 3.5 `GNVerbDriver` — the verification seam for breath-hold already exists

`GNVerbDriver.h` (1 009 lines) is a **timed script of player verbs pressed onto the real
pawn**, built precisely because an unattended PIE run emits no noise. Its header states
it at `:1`: *"a timed script of player verbs, applied to the real pawn."*

Its verb enum is `EGNVerbDriverVerb` (`GNVerbDriver.h:282`): `None`, `Wait`, `Jump`,
`ToggleFlashlight`, `Walk`, `StopWalk`, … An extensible enum driving public
`AGNCharacter` verbs. **Constrained grep for `Breath|Hide|HoldBreath` in
`GNVerbDriver.cpp`: 0 hits** — so breath-hold has no beat, but adding one is a data and
dispatch change against an existing harness, not new infrastructure.

This is the single biggest cost *reduction* available to option B, and it was not on the
prior lane's list. **Breath-hold is one of the few mechanics in this project that could
be verified unattended.**

---

## 4. Cost, file by file

Costs are engineering time excluding build/editor/PIE time. **Every option needs an
editor placement, and AGENTS.md §2.1 rule 5 permits exactly ONE editor lane per wave and
forbids it touching the build in the same wave** — so "one editor session" is a real
scheduling cost, not a rounding error.

### Option A — gazebo hiding spot only

⛔ **A trigger box alone is a dead flag and must not ship.** `AGENTS.md` §2.6: *"No
greyboxes, no TODO stubs, no dead code in shipped content."* A volume that sets
`bInHideVolume` which gates nothing observable is exactly that. So the smallest honest
version of "the gazebo hiding spot" is **the volume plus the one thing the volume is
for** — the exposure rule of `GAMEPLAY_LOOP.md:578`.

| # | File | Change | Est. |
|---|---|---|---|
| 1 | **NEW** `Source/GrandpaNight/GNHideVolume.h/.cpp` | `AGNHideVolume : ATriggerBox`; `Begin/EndOverlap` → set the pawn's `bInHideVolume` and `bCanJump = false`. New file pair ⇒ a build. | 0.75 h |
| 2 | `Source/GrandpaNight/Character/GNCharacter.h` | `UPROPERTY bInHideVolume`, `UFUNCTION IsInHideVolume()` — public seam so a test can read it (`GNTestAccessors.h` pattern) | 0.25 h |
| 3 | `Source/GrandpaNight/Character/GNCharacter.cpp` | one branch in `UpdateSprint` (`bCanJump` must refuse sprint, alongside the crouch/listen/peek refusals at `:376-379`), + the exposure emitter | 0.75 h |
| 4 | **NEW** test file, or `Tests/GNChaseTests.cpp` | overlap sets · overlap-end clears · sprint refused inside · the emitter fires at 0.5 and only inside — **4 tests** | 1.0 h |
| 5 | `Content/GrandpaNight/Maps/L_ParkNight.umap` | place **one** `AGNHideVolume` on the gazebo deck (**editor**), and measure whether the 38 cm step is climbable. ⛔ **Size it from `gen_props.py:173-220`, NOT from `PARK_GAZEBO`** (§2.8): the audio rect is 3 000 cm across against a 700 cm floor | 0.5 h editor |
| | | | **≈ 3.25 h** |

⛔ **Option A is incomplete by design** and I will not pretend otherwise. It gives the
player a place where *standing still has a consequence*. It does **not** give a reason to
choose that place over the 63 shrubs, because the same volume would be trivial to place
on any of them — and shrubs are not interiors.

### Option B — hiding + the toilet + breath-hold on stamina

Everything in A, plus:

| # | File | Change | Est. |
|---|---|---|---|
| 6 | `GNCharacter.h` | `bBreathHeld`, `GNIA_Breath` input action, `SetBreathHeld()`, `BreathHoldStaminaDrainRate = 1.2f` | 0.5 h |
| 7 | `GNCharacter.cpp` | **the third drain** as a new `else if` at the correct position in `:413-468`; the `bCanJump` disambiguation (`GAMEPLAY_LOOP.md:688-690` option iii); the forced-exhale (`:579`); **a `MapKey` on Space** — `EKeys::SpaceBar` is already bound to `JumpAction` at `:255` | 1.5 h |
| 8 | `GNCharacter.h/.cpp` | retitle the pool comments: **three** claimants now, and `SprintStaminaPool` is 6/6/8 (§2.3) | 0.25 h |
| 9 | `GNVerbDriver.h/.cpp` | `EGNVerbDriverVerb::HoldBreath` + a beat inside a hide volume — so PIE can prove it | 0.75 h |
| 10 | **THE HUD — from zero** | new `UGNHudWidget` root, `WBP_StaminaBar` equivalent, breath skin, **plus the two skins' visibility rule** (`UI_SPEC.md:146`: `Hidden = !IsChaseActive() && !bInHideVolume`), plus a 2 Hz pulse tick (`UI_SPEC.md:145`). **There is no HUD today** (§2.4). A `BlueprintImplementableEvent` with no widget is a fire nobody answers. | **4–6 h** |
| 11 | **the toilet** | author `.obj` from `gen_park_props.py`'s **additive** primitives. A boolean/CG/subtract/`void(` grep over all **1 022** lines returns **0**; all 14 `Mesh` methods are additive. ✅ **But an opening is achievable the same way the kiosk's serving hatch is** — `gen_park_props.py:762-764` states the intent (*"+Y built AROUND the hatch opening so the hatch is a real hole"*) and `:768-771` hand-places the four surrounding boxes (left / right / over / under). So the honest constraint is *every opening must be authored as explicit surrounding geometry; there is no interior cavity to cut into* — not "openings are impossible". Import, place. ⚠ **Scale decision:** AGENTS.md §2.2 rule 2 names exactly four metre-authored meshes; a new park mesh is metres@100 like its neighbours or cm@1 like everything else, and the rule does not say which | 1–2 h + editor |
| 12 | Tests | breath drains at 1.2 · no drain outside a hide volume · no drain beyond 300 cm · no jump while hiding · forced exhale on empty — **5 tests** | 1.5 h |
| | | | **≈ 10–13 h** |

### The honest ratio

**Option B is roughly 3–4× Option A in engineering time — but that ratio is misleading,
and the reason is the most important thing in this report.**

| | A | B |
|---|---|---|
| The *mechanic* | ~2 h | ~3 h |
| The *verification* | ~1 h | ~2 h |
| **The HUD** | 0 | **4–6 h** |
| Geometry | 0 | 1–2 h |

⛔ **Option B's dominant cost is not hiding. It is the HUD, which does not exist, and
which is a *stated gap in its own right*** (`GDD.md:189`). Hiding is the *excuse* to
build a HUD the game needs anyway. Presenting option B as "add breath-hold" understates
it by an order of magnitude and would produce a second surprise six hours in.

**The reverse framing is the useful one: option B is really "build the HUD, scoped to one
bar".** If LO wants the HUD, breath-hold is a good way in and the cost collapses. If LO
does not want the HUD, breath-hold cannot be expressed to the player at all, and its
honest scope reduces to option A.

---

## 5. ⛔ Contradictions — where the spec disagrees with itself, and with the code

**Ten found. C1, C2, C3, C4 and C6 are the ones that would actively mislead an
implementer.**

### C1 — ⛔ The shipped source contradicts itself about its own pool, 46 lines apart

`GNCharacter.cpp:404-406`:

> `// The pool has THREE claimants now, and this is the only place that`
> `// arbitrates: sprint spends it, listening spends it, and neither spends it`
> `// while the other does. Recovery is the remaining case.`

`GNCharacter.cpp:450`, **in the same function**:

> `// pool, two claimants, and the tension is free.`

Both are defensible readings of "claimant" (one counts recovery, one counts drains) and
the code beneath them is correct. **They still disagree, in the function that arbitrates
the pool, about how many claimants the pool has.** `GNCharacter.h:759` sides with two:
*"A single stamina pool serves listen and sprint."*

⚠ **And this becomes actively dangerous under option B.** Breath-hold is proposed as the
third *drain*. After it ships, `:404`'s "THREE" becomes accidentally right and `:450`'s
"two" becomes definitely wrong — but for the wrong reason, and a reader who trusts
`:404` would conclude the comment had always been correct and learn nothing. **Rewrite
both.**

### C2 — ⛔ `README.md` collapses `E` and `Space` onto one key; the GDD splits them

`README.md:1175`, the controls table's `E` row:

> `| **E** | ~~укрытие / задержать дыхание~~ | — | — | — | ❌ **кода нет, бинда нет** | — | — |`

**README puts *both* cover and hold-breath on `E`.**

`GDD.md:92` puts them on **two different keys**: `E` for cover, and
**«задержать дыхание» (пробел)** — *Space* — for hold breath.

`GNCharacter.h:138-141` correctly assigns **Space**.

⛔ **`GNFearToolsTests.cpp:1655-1656` inherits README's collapsed version and pins it:**

> `TestTrue(TEXT("peek is bound to Q, the key that collides with no other verb "`
> `"(E is reserved by README 3 for hold-breath)"), bPeekIsQ);`

So a green test asserts a reason that the GDD contradicts. **Whoever builds hiding will
read "E is reserved for hold-breath", bind hold-breath to E, and collide with jump** —
which is bound to Space (`GNCharacter.cpp:255`).

### C3 — ⛔ The GDD contradicts itself on one bar versus two, and never resolves it

- `GDD.md:92` — «шкала воздуха». *"air meter."* Reads as **its own bar**.
- `GDD.md:233` — «Стамина связана с дыханием». *"Stamina is tied to breathing."* Forbids a
  second pool.

The resolution — **one bar, two skins** — is made by `GAMEPLAY_LOOP.md:583`
(*"One bar. Two skins. No second widget."*) and adopted by `UI_SPEC.md:133`. **Neither is
the GDD, and the GDD is not amended.**

⛔ **Consequence:** an implementer who reads the GDD as the design authority — as
`horror-mechanics.md:12` instructs (*"`GDD.md` is the design authority"*) — builds a second
widget. `horror-mechanics.md:109` even reaches the right *reasoning* in the wrong place:
*"there is one stamina bar, so there can be one recovery rate."* The insight is in the
topic file; the instruction is in the GDD.

### C4 — ⛔ `docs/topic/horror-mechanics.md` is wrong about who owns the pool

`horror-mechanics.md:103`, verbatim:

> `Player-side: `Stamina (sprint)` = 6.0 s pool, 12.0 s recovery — sprinting only, never`
> `walking, and never fatal.`

and `:40`:

> `| Stamina | pool **6 s**, recovery **12 s** (`:189`, `:194`) | 12 s linear from zero (`GNCharacter.cpp:156-157`) |`

**"Sprinting only" is false.** Listening drains it at `GNCharacter.cpp:459`. The topic
file predates the listen drain. ⛔ **And this is the file the reader is pointed at for
exactly this question** — it is the doc that says the hiding verb is missing (`:183`) and
therefore the doc an implementer will trust about the pool the hiding verb must share.

(It also carries `GNCharacter.cpp:156-157` and `:189`/`:194` as the pool/recovery cites.
Measured: the profile is declared at `GNCharacter.h:734`/`:740`; recovery is applied at
`GNCharacter.cpp:466-467`. **Three more stale pointers.**)

### C5 — ⛔ The breath-hold design document anchors itself on stale GDD lines throughout

`GAMEPLAY_LOOP.md` is the design authority for this mechanic. Every one of its GDD
citations I checked is wrong:

| `GAMEPLAY_LOOP.md` cites | For | What that GDD line actually is | Truth |
|---|---|---|---|
| `:517` (quotes the cover verb) | the `E` verb | `AudioMaxChannels` audio prose | **`GDD.md:92`** |
| `:513` (quotes stamina↔breath) | the pool coupling | **a blank line** | **`GDD.md:233`** |
| `:573`, `:722` | the park shelters | an audit note on `AwardNightSurvived` | **`GDD.md:77`** |
| `:106` | the core loop | `GNShotDirector` callers | **`GDD.md:87`** |
| `:106` | the 40 m / 120 m noise radii | *"Смена камеры — не катсцена"* | **`GDD.md:90`** |
| `:106` | the win gates | audio-voice-limit prose | **`GDD.md:93`**/`:97` |
| `:591` | sprint scoped to chases | a FLAC row | **`GDD.md:231`** |

`UI_SPEC.md:503` likewise cites `GDD.md:39-43` for the key set → truth is `GDD.md:87-93`.

⛔ **The reason is structural and worth naming: `GDD.md` had a large audit block
prepended, shifting everything.** `GDD.md:27-49` is now entirely audit prose. **Any
citation into `GDD.md` below line ~60 is wrong**, and this project's docs contain at
least a dozen such citations, inherited across four documents.

### C6 — ⛔ `GNCharacter.h:513` cites a document location that does not exist

`GNCharacter.h:513-514`, verbatim:

> `* ui_spec §2.5 item N-4 files that as a separate `GNIA_Interact` action plus`
> `* a HideVolume actor.`

**`Research/UI_SPEC.md` has zero occurrences of `2.5` and zero of `N-4`.** Its §2 is
*"Type and layout"* (`:59`) and its stamina spec is **§3.3** (`:131`).

⛔ **But the item `N-4` is real** — it is in a *different, older* file:
`Research/ui_spec_2026-09-27.md:525` (`| **N-4** | Cover / interact on `E` | A new
`GNIA_Interact` action + a `HideVolume` actor + `bInHideVolume` | gameplay |`) and `:1476`.

**So this is a half-real citation: the requirement exists, the pointer to where it lives
does not.** Worse than either a real pointer or a wholly phantom one — a reader who opens
`UI_SPEC.md` concludes the requirement was invented.

### C7 — ⛔ `GAMEPLAY_LOOP.md`'s Space-collision premise is obsolete, and it reads as hypothetical

`GAMEPLAY_LOOP.md:680`, verbatim:

> `GDD §2.4 (`GDD.md:42`) binds **Space** to breath-hold. GDD §12/§2.2 need **a jump key**
> … **`GNCharacter.cpp:90-95` maps F / Ctrl / C / Shift and no jump key at all** — there
> is no conflict *today* only because there is no jump.`

**All three claims are now false.** Jump exists and is mapped: `GNCharacter.cpp:255`
`IMC->MapKey(JumpAction, EKeys::SpaceBar);`. The conflict is **live, today**, not
hypothetical.

⛔ This changes option B's risk profile. `GAMEPLAY_LOOP.md:688` sells its option (iii) as
*"✅ **zero cost**, and it is already UE's idiom"*. It is zero **new input asset** — but
it requires binding a second action to a key that already has one, and deciding the
resolution order at bind time. That is a real binding change against a
**test-pinned** 9-action count (`GNFearToolsTests.cpp:1667-1668`,
`TestEqual(…, NumMapped, 9)`). **Building breath-hold takes that test from 9 to 10 and
requires editing the assertion** — plus the `GNFearToolsTests.cpp:1655` E-escrow
assertion of C2. Two green tests must be **deliberately retired**, not merely satisfied.

### C8 — `GAMEPLAY_LOOP.md:578`'s breath loudness fails against the real footstep ladder

Developed in §3.2. `[PROPOSED] 0.5` is quieter than a walk (`0.55`), so the GDD's
dramatic beat inverts. **This is the finding most likely to be missed, because the
number satisfies every constraint it was checked against.**

### C9 — Three more stale pointers, in the one header that documents the stamina API

`GNUIStatics.h:120`, `:124`, `:125` — all inside the doc block for
`GNStaminaNormalized`:

- `:120` cites `GNCharacter.cpp:511-518` for `GetStaminaNormalized` → measured at
  **`GNCharacter.cpp:1191`**. `:511-518` is a comment about `MaxWalkSpeed`.
- `:124` cites `GNCharacter.h:137` for `OnStaminaChanged` → measured at
  **`GNCharacter.h:556`**. `:137` is the `GDD.md:167` jump comment.
- `:125` cites `GNCharacter.cpp:267-272` for "quantised to 20 steps" → measured at
  **`GNCharacter.cpp:488-492`**. `:267` is `void AGNCharacter::BeginPlay()`.

`UI_SPEC.md:135-136` repeats the two header pointers (`:87-88`, `:128-129`) — both wrong
the same way. `GNCharacter.cpp:1427` and `GNVerbDriver.h:288`/`GNVerbDriver.h:36` carry
more (`GNCharacter.cpp:235` for the BeginPlay fill → actually `:305`;
`GNCharacter.cpp:756` for the landing call → actually `:803`).

### C10 — ⚠ Recorded as **wording**, not falsehood

`GNCharacter.h:736-738`:

> `/** [PROPOSED] Seconds of not-sprinting to refill the pool from empty, outside`
> ` *  a chase. CHASE_1 uses 12 and CHASE_2 uses 10. Twice the pool on a chase`
> ` *  with flat ground, so a panicked sprint costs more than a clean one. */`

CHASE_1 is 6 → 12, exactly **twice** ✓. CHASE_2 is 8 → 10 = **1.25×** ✗. But the sentence
says *"on a chase with **flat ground**"*, which names CHASE_1 (the yard), so as written
it is defensible. **I record this as ambiguity, not error** — being fair to a comment
that is merely under-specified matters more than manufacturing a tenth contradiction.

---

## 6. Is it worth doing at all?

Arguing from LO's bar — «офигеть круто» — not from effort.

### The case for, which is stronger than I expected

1. **It is the only verb in the game where the player chooses a cost.** Listen, crouch,
   walk, sprint and flashlight are all *reactions*. `GDD.md:92`'s cover is the one line
   where the player says *I will be here, and this is what it will cost me*. A horror
   game with no place to be afraid is a corridor simulator, and this project has spent
   its effort on Grandpa's behaviour — a behaviour that only pays off when the player has
   somewhere to hide from it.

2. **`GDD.md:233` is why the shipped listen drain is good, and it is load-bearing for
   hiding.** `GNCharacter.cpp:445-450` already prices listening against the escape
   reserve. Hiding is the second claimant that turns a stamina *meter* into a stamina
   *budget*. The GDD's best idea is already half-implemented by accident, and breath-hold
   is the other half.

3. **The spec and the build disagree about the shape of the game.** `GDD.md:77` names four
   park shelters and `:78` three factory ones; the player can use **one** of seven as
   anything but scenery, and **one of the seven — the toilet — has never existed in any
   form** (zero files project-wide). `GDD.md:78` makes hiding the factory phase's
   *primary* verb, in the phase whose stated tactic is standing still.

4. **It is unusually verifiable for this project.** `GNVerbDriver` (§3.5) already presses
   verbs onto the real pawn in an unattended PIE run, and this is the only candidate
   mechanic in the repo that could use it end-to-end. The project's single most
   reliable evidence pattern is already aimed at this feature.

5. ⛔ **The audio lane has already built half of it, and named it.** §2.8:
   `author_audio_zones.py:1363-1366` calls the gazebo *"the one place in the park where
   the rain changes pitch"* and *"the audible shelter"*, ships a reverb impulse and a
   zone for it, and has a **green test** pinning the asset to the level. The carousel is
   sheltered too, under the same impulse. **This is not a new design idea being
   introduced into a game that lacks one — it is a design the project has already half
   committed, in a different medium, and has not finished.** A player who walks into the
   gazebo today hears it work as a shelter and can do nothing with it. That gap is
   audible, not theoretical.

### The case against, which is also strong

5. **It is outside the 12 outcomes.** Not "adjacent" — absent from the list.

6. **The part that makes it a *rule* cannot be finished.** The 3 m exposure rule's entire
   observable behaviour is *"Grandpa hears you."* `GNThreatPerceptionTests.cpp:387-392`
   states that the engine's hearing pipeline is unverified in this project. The
   affiliation gate is now committed (`993471b`) — real progress — but "the gate is
   proven, the hearing is not" still holds.

7. **A stub is worse than nothing, and option A without the emitter is exactly a stub.**
   `AGENTS.md` §2.6 forbids TODO stubs and untested paths in shipped content.

8. **Option B's price is the HUD, which is a different, already-declared gap.** Dressing
   that as "add breath-hold" would hide a 4–6 h item inside a 3 h one.

9. **The blocking contradiction is a *design* one and is LO's.** C2 (which key?), C3
   (one bar or two?), and the 0.5-vs-0.55 loudness of C8 are all taste, not engineering.
   Building before they are settled means building the wrong thing well.

### My honest answer

**The mechanic is worth having. The work is not worth starting this session.**

Both halves of that sentence are load-bearing. The mechanic is genuinely the best
unbuilt idea in the GDD and its architecture is already proven in shipped code. But it
cannot be *finished* — it waits on a hearing pipeline nothing in this project has
observed — and starting it now means ending a session with either a stub or an
unresolvable spec question. `AGENTS.md` §2.6 makes the first a violation and §5's
contradictions make the second a coin flip.

---

## 7. Recommendation

### **Option A1 — one `AGNHideVolume` on the gazebo deck plus the 3 m exposure rule. No `E` verb, no breath-hold, no HUD, no toilet. Gated behind one PIE run that observes the hearing pipeline.**

**Why this slice and not a bigger one:**

1. **It is the smallest thing that is a real mechanic rather than a place.** The volume
   plus the emitter means standing in the gazebo has a *consequence* Grandpa can act on.
   Volume alone is a dead flag (§4) and the emitter is the whole point of the volume.
2. **It needs no new input asset and no HUD, so it can be verified without either.** The
   observable is a state change plus one `[GNLog]` line copied from the existing footstep
   pattern (`GNCharacter.cpp:1686`). The air bar is what would force a HUD, and the HUD is
   the 4–6 h item, not the mechanic.
3. **It exercises the exact seam every later hiding slice depends on.** If the hearing
   pipeline cannot be observed, breath-hold's tension cannot be observed either, and the
   whole feature is unprovable. Finding that out *now*, on a one-volume slice, is worth
   more than finding it out after 13 hours.
4. **The gazebo is the right first volume because it is a real interior** — 700 cm of
   clear floor, 247 cm of headroom, no walls, already imported, and confirmed at
   AGENTS.md §2.2 rule 2's required actor scale 100 (`AGENTS.md:113-114` names
   `SM_Gazebo` explicitly). A shrub is not an interior, and putting the first hide volume
   on a shrub would make "hiding" mean "standing near a hedge", which is not the
   mechanic. It is also **the** space the audio lane already authored as the park's
   shelter (§2.8), so the two halves would finally agree on which place is which.
5. **It creates the seam the toilet can fill later.** Once `AGNHideVolume` exists,
   dropping a second instance on the new toilet is an editor placement and nothing else.

**Sequencing, with the gate stated as a gate:**

```
[0] ONE PIE run that observes UAISense_Hearing's distance/occlusion end-to-end.
    ← THE GATE. Everything below assumes this lands. If it does not, stop:
      the mechanic is unprovable and the honest move is to say so.
        │
        ▼
[1] measure the gazebo's 38 cm deck step against MaxStepHeight   (§2.6, UNVERIFIED)
        │
        ▼
[2] AGNHideVolume + bInHideVolume + bCanJump + sprint refusal + the 0.5 emitter  (~2 h, 4 tests)
        │
        ▼
[3] place ONE volume on the gazebo deck in L_ParkNight           (editor lane)
        │
        ▼
[4] fix the contradictions in C1-C9 as a separate, cheap, doc-and-comment commit
```

**Step [4] is not housekeeping — it is the deliverable most likely to be quietly skipped
and most likely to be needed.** Nine stale pointers, one self-contradictory comment pair
46 lines apart, a green test asserting a reason the GDD contradicts, and a
`[PROPOSED]` constant that is quieter than walking. Every one of those will be inherited
by whoever builds this next, and this project has retracted unverified claims nine times
over.

**Deliberately not recommended, and why:**

- **Breath-hold** — right mechanic, wrong moment. Its only player-facing expression is a
  bar that does not exist (§2.4), it needs two green tests deliberately retired (C7), its
  loudness number is wrong (C8), and it cannot be finished before [0].
- **The toilet** — pure geometry with no mechanic attached. It closes a named hole in
  `GDD.md:77` and is worth doing **if and only if** a geometry pass is already running.
  It is also the cheapest of everything here and the least valuable alone: a shed the
  player cannot hide in.
- **The `E` verb** — `GAMEPLAY_LOOP.md:722`'s overlap-only argument is good, but it is a
  *design* argument about an input the GDD names explicitly, and C2 shows the project
  already disagrees with itself about which key. **LO's call, not a task estimate.**
- **The factory's three shelters** (`GDD.md:78`) — a second level's worth of volumes that
  no brief has counted. Worth filing, not worth estimating here.

---

## 8. Deltas from `Research/hiding_mechanic_gap_2026-10-04.md`

I inherited no line numbers, but I read that document before starting, so a reader
comparing the two needs to know what changed.

| Claim in the prior report | Status this session |
|---|---|
| Affiliation fix uncommitted, at `GNThreat.cpp:911-913` | **Now committed** as `993471b`. Line numbers unchanged. |
| Stamina is a two-claimant pool | ✅ **Confirmed, independently**, with the two claimants quoted at `GNCharacter.cpp:417` and `:459`. |
| Gazebo: N=8, R=3.2, deck 0.38, no walls | ✅ **Confirmed** from `gen_props.py:173-220`; I added the derived UE-unit figures and the `MaxStepHeight` risk. |
| 64 shrubs; toilet absent | ✅ **Confirmed**; toilet absence extended to a whole-project `*Toilet*` glob returning zero files. |
| Zero trigger volumes in the park | ✅ **Confirmed** by re-reading the census. |
| 9 actions / 13 `BindAction` / 12 `MapKey` / 18 keys | ✅ **12 `MapKey` and 18 `EKeys::` tokens independently reproduced.** I did not re-derive the `BindAction` count this session — **UNVERIFIED** here. |
| Two `MakeNoiseForAI` callers | ✅ **Confirmed.** My first scan said 12; the constrained scan says 4 (2 callers, 1 decl, 1 def). |
| Breath loudness `[PROPOSED] 0.5` | ⛔ **Newly shown to be wrong** (§3.2) — quieter than a walk. Not raised before. |
| Pool is 6.0 / 6.0 / 8.0 across contexts | ⛔ **New**: breath budget becomes 5.0 s or **6.7 s** in CHASE_2 (§2.3). Not raised before. |
| `GNVerbDriver` as a verification seam | ⛔ **New** (§3.5) and not in the prior report's cost table. |
| No HUD at all | ⛔ **New and load-bearing for sizing** (§2.4): the prior report said *"the widget does not [exist]"* about the bar, without establishing that the whole HUD is absent, so its option-B cost is understated. |
| Breath `Space` binding is "zero cost" | ⛔ **Corrected**: needs a 9→10 action-count edit and an `E` assertion retired (§C7). |
| `bInHideVolume` blocked on the affiliation fix | ⚠ **Narrowed**: the *emitter* is verifiable headless; only the *consequence* needs the pipeline (§3.3). |

---

## 9. Verification limits of this lane

- **No build, no tests, no editor, no PIE.** Every runtime statement is read from source
  or from an on-disk artefact. Nothing here was observed live.
- **`UNVERIFIED` — `MaxStepHeight`.** Never assigned in project source; the engine's
  default cannot be derived without engine source, which is not on this machine. **A 7 cm
  miss would make the gazebo deck unclimbable** and must be measured before placement.
- **`UNVERIFIED` — gazebo actor transform and instance count.** The census records `loc`
  and `scale` as empty arrays and labels actors `StaticMeshActor_NN`. `find_actors(name=…)`
  was deliberately not used; it filters on LABEL (AGENTS.md §2.5).
- **`UNVERIFIED` — whether any shrub clump is dense enough to hide in.** Same cause.
- **Verified and no longer inherited:** AGENTS.md §2.2 rule 2's metre-at-scale-100 list
  does name `SM_Gazebo` (`AGENTS.md:113-114`), so §2.6's "already at the correct scale"
  is derived here, not carried over. `SetHidden` / `bHidden` / `BlendMode` are **zero**,
  and the three `SetActorHiddenInGame` hits are one function plus two comments (§2.9) —
  so the hiding surface is zero by every route I could construct a needle for.
- **`UNVERIFIED` — `GNThreat.cpp`'s "he hunts by sound and is nearly blind" / sight
  unconfigured.** Inherited as a reading, not re-derived here. It matters only to whether
  the 1.05 m gazebo railing is a concealment problem.
- **`UNVERIFIED` — `BindAction` call count** and the current suite pass/fail state. Not
  re-derived this session; I did not run `run_suite.ps1` (no build, per the brief).
- **`.cpp` line numbers are valid for the 1760-line `GNCharacter.cpp` at mtime
  04.10.2026 20:15:39.** `GDD.md` is ` M` in the working tree; its 233 lines were read
  from the working-tree copy. `GNCharacter.h` (1120 lines, 02.10) and `GNThreat.cpp` were
  clean at read time.
- ✅ **No mid-session drift.** Every file in the §0.1 table was re-measured after the last
  edit: all line counts and mtimes **unchanged**, so no citation in this report was
  invalidated by a parallel lane. Other lanes *were* active during this session
  (`GNGameUserSettings.*`, `_staging/run_suite.ps1`, and four other `Research/*.md`
  changed) — none of them is cited here.
- **The hours in §4 are engineering estimates, not measurements.** They exclude build,
  editor and PIE time, and the editor component is governed by AGENTS.md §2.1 rule 5
  (one editor lane per wave, never with the build).