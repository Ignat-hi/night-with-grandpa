# GAMEPLAY LOOP — Night with Grandpa / Ночь с Дедом

> **Purpose:** a *playable-loop specification*. Precise enough that a designer can build the HUD, tune the AI, and script the levels from it, and precise enough that a tester can verify each beat with a named method.
>
> **Status:** proposal/specification document. It does **not** override `GDD.md` and it does **not** edit it. Every GDD claim is quoted with its line number. Every value I derived is marked `[PROPOSED]`. Anything I could not find is marked `NOT IN GDD` or `UNVERIFIED`.
> **What this document changed:** nothing. `GDD.md`, `Source\`, `Config\`, `Content\`, `Audio\` and the `.uproject` were **read, never written**. No editor, Blender, REAPER, UBT build, llama-server or `ask-eyes.ps1` was launched.
>
> **Author:** Agent 3 of 8, wave 3 (2026-09-25).

---

## 0. Verification basis / Основание проверки

| Source | What was read | Note |
|---|---|---|
| `E:\GNight\GDD.md` | **168 lines, in full** | Design document of record. §2 = core loop, §2.1–§2.5 = perception/noise/flashlight, §9/§10 = phases 3/4, §12 = chases. |
| `Source/GrandpaNight/GNCharacter.h` | **232 lines, in full** | Last written 2026-09-25 22:05:50. |
| `Source/GrandpaNight/Character/GNCharacter.cpp` | **379 lines, in full** | Last written 2026-09-25 22:06:28. |
| `Source/GrandpaNight/GNThreat.h` | **180 lines, in full** | Last written 2026-09-25 22:04:39. |
| `Source/GrandpaNight/GNThreat.cpp` | **419 lines, in full** | Last written 2026-09-25 22:04:58. |
| `Source/GrandpaNight/GrandpaNightGameMode.h/.cpp` | **109 + 130 lines, in full** | Last written 2026-09-25 22:05:10 / 22:05:18. |
| `Source/GrandpaNight/GNGameTypes.h` | **35 lines, in full** | |
| `Source/GrandpaNight/GNVoiceSubsystem.h` + `.cpp` (tail) | 167 lines + `:330-379` | To confirm the subtitle-widget stub. |
| `Research/BEAT_SHEET.md` | 271 lines, in full | Adopted, not contradicted. |
| `Research/CHASE_SPECS.md` | 425 lines; §2, §3, §4, §5, §6.2, §8, §9 | Adopted, not contradicted. §8's compile blocker is now closed — see §0.1. |
| `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md` | 984 lines; §2.7, §2.8, §3.7, §4.1, §4.3, §4.4, §4.5 | Adopted. §4.1's mandatory enum change has landed — see §0.1. |
| `Research/CAP_HOOD_RULING.md` | headings + scope | Not contradicted. |
| `Research/rt_evidence.md` | 210 lines, in full | Level facts + the "no console-exec tool" fact. |
| `Research/CLAIMS_LEDGER.md` | 250 lines, in full | Re-read before reporting. §0.2 records what it changed. |
| `_staging/imgdiff.ps1` | 69 lines, in full | The validated differ. |
| `Research/shots/rt_on_A.png` + `rt_on_B.png` | **diffed by me this session** | See §0.3. |
| `Research/.actors_raw.txt`, `Research/shots/*` | directory listing | Actor/shape census. |

### 0.1 Two upstream claims that are now STALE — corrected here, not silently

**These are load-bearing for other lanes. Both were true when written and are false now.**

#### (a) `CHASE_SPECS.md` §8 — "`GNCharacter.h` does not currently compile" — **CLOSED**

`CHASE_SPECS.md:379-398` states, verbatim: *"`GNCharacter.h` does not currently compile, and it is being edited right now"* and lists six header-only declarations. That was accurate against a **210-line** header dated 22:05:37. The header is now **232 lines**, dated **22:05:50**, and `Character/GNCharacter.cpp` is **379 lines, dated 22:06:28** — it was previously 7,488 B dated 13.09 and is untouched-since.

Every one of the six items is now implemented. Verified by reading the current files:

| `CHASE_SPECS.md` §8 claim | Current state | Cite |
|---|---|---|
| `bSprintActive` not declared | **declared** | `GNCharacter.h:210` |
| `bChaseActive` not declared | **declared** | `GNCharacter.h:202` |
| `GetStaminaNormalized()` no definition | **defined** | `GNCharacter.cpp:316-325` |
| `SetChaseActive()` no definition | **defined** | `GNCharacter.cpp:296-306` |
| `SetSprintHeld()` no definition | **defined** | `GNCharacter.cpp:308-314` |
| `HandleSprintStart/End()` no definitions | **defined** | `GNCharacter.cpp:286-294`, bound at `:183-184` |

`CHASE_SPECS.md:313-315` §6.2 rows 1–3 ("header only") and `:315` ("the runtime IMC bootstrap maps WASD/arrows/mouse/F/Ctrl/C **and not Shift**") are **also stale** — Shift is mapped at `GNCharacter.cpp:95`.

**The chase-sprint code is complete and coherent. Stop re-flagging it as a compile blocker.**

#### (b) `LEVELS_TOWER_HOMEDAWN_SPEC.md` §4.1 — "`EGNSceneId` extension is the one mandatory change" — **DONE**

The spec instructs inserting `TowerNight` and `HomeDawn` at `GNGameTypes.h` between line 23 and 24. `GNGameTypes.h:24-25` now read, verbatim:

```cpp
	TowerNight		UMETA(DisplayName = "Phase 3 — Water Tower (Водокачка)"),
	HomeDawn		UMETA(DisplayName = "Phase 4 — Grandmother's Flat at Dawn (Дом)"),
```

Append-only, in declaration order, `ParkNight = 0` / `FactoryNight = 1` preserved. **The instruction was followed correctly.** The spec's Phase-1 compile step is done.

⚠ **The spec is still right that nothing consumes the enum.** `EGNSceneId` is still referenced nowhere outside `GNGameTypes.h` — I grepped all 8 source files. Per-level dispatch remains GameMode-Blueprint-only (`LEVELS_TOWER_HOMEDAWN_SPEC.md` §4.3), which is still the right answer.

### 0.2 `CLAIMS_LEDGER.md` — what it changed in my work

Re-read in full at 2026-09-25, after the last write to this document's subject matter. **The ledger is entirely about licences, RTX/hardware and LLM tooling; it contains no claim about the gameplay loop, the C++, the levels or the GDD.** I checked specifically for: hearing, loudness, stamina, breath, jump, HUD, input binding, night clock, `JumpZVelocity`, `AirControl`, `EGNSceneId`. **Zero hits.**

The ledger did not correct or invalidate anything I relied on. Two rows are worth recording as *adjacent* facts that constrain this document without touching it:

- **Row 12 / §RECOMMENDED:** all 44 XTTS-v2 voice lines are **CPML non-commercial at the level of the *output***, not just the weights — verbatim `This license allows only non-commercial use of a machine learning model and its outputs` and `Use for revenue-generating activity … is not a non-commercial purpose.` ⚠ **This is a direct constraint on §9 (HUD/subtitles) and §7:** the subtitle widget specified below is technically correct and legally unshippable in a commercial build. It is spec-only until the voice is replaced. `CHASE_SPECS.md:252-261` reaches the same wall for the heartbeat music and reaches it correctly.
- **Row 17 / §RECOMMENDED:** the SM5/SM6 statement must read *"the project targets SM6 only"*, not *"UE 5.8 is SM6-only."* Recorded here so no lane copies the wrong phrasing into a gameplay doc.

### 0.3 The image-diff noise floor — **re-measured and confirmed by me, not taken on trust**

The orchestrator's brief states a **9.88 %** static-scene noise floor over 0.7 s. I re-measured it rather than copying it:

```
& E:\GNight\_staging\imgdiff.ps1 -A Research\shots\rt_on_A.png -B Research\shots\rt_on_B.png
Size=753x856
DiffPixels=63706
TotalPixels=644568
DiffPercent=9.8835
Tolerance=12
```

**`DiffPercent = 9.8835 %` — confirmed to 4 decimal places.** Source pair: `rt_on_A.png` (written 23:17:24) and `rt_on_B.png` (23:17:26) — **1.0 s apart wall-clock**, identical camera transform, identical cvar state, no console exec in between (`_staging/shots_rton.json` shows both entries with the same `x/y/z/pitch/yaw/roll`, `sleepAfter: 700` on the first only).

**So the operative rule for every visual test in §10: a pixel delta below ~10 % on a static scene proves nothing.** The floor is 9.88 %; the threshold is 10 %; anything at or under the floor is indistinguishable from camera jitter.

**Positive control, and the failure mode the differ must never repeat.** `_staging/imgdiff.ps1:3-5` carries the warning verbatim:

> *bitmaps are copied into real byte[] via `Marshal.Copy` -- indexing an Int64 Scan0 pointer in PowerShell silently returns the address itself, not a byte, which makes every comparison read identical garbage (a false 0% on any pair of images).*

A differ with that bug returns **0.00 % for every pair, including two completely different images.** **Every §10 row therefore carries a mandatory self-test: run `imgdiff.ps1` on the *same file twice* and require `DiffPercent=0`, and on two known-different files and require `DiffPercent>10`.** A differ that fails its own self-test invalidates every row that depends on it.

---

## 1. The loop in one paragraph

> **The loop.** Ignat stands still and listens (hold **Ctrl**): the world narrows, the rain drops back, and Grandpa's wet boot-steps resolve into a bearing — that is the only reliable information channel in the game, because he hunts by sound and barely sees (`GDD.md:24`, `GDD.md:37`). He reads the bearing, decides, and moves: crouch (**C**) and cross the cover gap, or walk and eat the risk that a 22-metre-old ear catches him first. Every 1.2 m of travel emits a noise event, and the emitter's loudness is the whole stealth economy — crouched is 2.2× quieter per event (`GNCharacter.h:229`), sprinting is 3.0× louder (`GNCharacter.h:172`, derived from `GDD.md:40`'s 40 m / 120 m). When a noise lands above his stalk threshold he stops wandering and creeps to the spot he last heard (`GNThreat.cpp:236-239`); when the noise goes quiet for 3 s he commits and charges it (`GNThreat.cpp:392-398`); within 2.2 m in the dark he is on you (`GNThreat.cpp:368-373`). The only lever against him is her husband's flashlight (**F**), and it is a dilemma, not a tool: hold it on him from beyond 9 m for 1.2 s and he shields his face and flees (`GNThreat.cpp:350-355`); put it on him inside 9 m and he lunges and the night is over (`GNThreat.cpp:341-349`). In cover (**E**, not yet built) you can hold your breath (Space, not yet built) if he is inside 3 m (`GDD.md:42`) — and if breath and sprint draw on the same pool (`GDD.md:168`), you cannot flee and hold still at once. Repeat СЛУШАЙ → ОЦЕНИ → ДВИГАЙСЯ/ЗАМРИ → ОБОРОНЯЙСЯ (`GDD.md:37`) until the per-level win gate fires: the entrance door in Phase 1 (`GDD.md:43`), 6:00 on the drying-shop floor in Phase 2 (`GDD.md:43`), the window in Phase 3, the held door in Phase 4.

**One beat that is *not* in the loop and must stay out:** sprint. `GDD.md:166` scopes it — «стамина-спринт (Shift **только в chase**)» — and the code enforces it with a single boolean (`GNCharacter.cpp:137`, `bChaseActive`). Anyone adding a second path to sprint breaks the design.

---

## 2. The night structure

### 2.1 The night-structure table

Tension is `[PROPOSED]`, 1 = safe, 10 = the beam is on him and you are inside 9 m. All other columns are cited.

| Game hour | Clock (real) | Phase / level | Player objective | Grandpa's state | Tension 1-10 | What changes |
|---|---|---|---|---|---|---|
| **0.0 – 0.5**<br>00:00 – 00:30 | 00:00 – 00:30 `[PROPOSED]` | **1 — «Чёрный пруд»**<br>`L_ParkNight` **(EXISTS)** | Reach the entrance door from the bus stop (`GDD.md:27`) | `Wander`, patrolling his round — «Дед уже вышел на свой обход» (`GDD.md:27`) | **2** | Carousel creaks in time with invisible footsteps (`GDD.md:19`). He is a **schedule**, not a threat. The player has not yet seen him. |
| **0.5 – 2.0**<br>00:30 – 02:00 | 00:30 – 02:00 | 1 | as above | `Wander` → first `Stalk` on the first noise. On a wrong step, `Stalk` at 260 cm/s, then `Charge` at 520 cm/s after 3 s of silence (`GNThreat.cpp:236-246`) | **4** | **The beat turns on the first footstep.** This is where the player learns that movement is the resource. Crouch-or-not is the first real decision. |
| **2.0 – 3.0**<br>02:00 – 03:00 | 02:00 – 03:00 | 1 | as above, ~60 m to the gate `[PROPOSED]` (`CHASE_SPECS.md:307`) | `Charge`, committed. Flashlight in face = death; flashlight at range = `Retreat` for 8 s (`GNThreat.h:91`) | **8** | **CHASE_1** (`GDD.md:166`): 20 s, 8 s sprint / 12 s forced walk, ≈ 60.8 m (`CHASE_SPECS.md:126-139`). The locked door is the trigger. |
| **3.0 – 4.0**<br>03:00 – 04:00 | 03:00 – 04:00 `[PROPOSED]` | **2 — «Кожзавод №4»**<br>`L_FactoryNight` **(EXISTS)** | Reach the drying shop's 2nd floor (`GDD.md:28`) | `Wander` → `Stalk`, with the park's toolkit degraded | **5** (drop, not rise) | **He changes tactics** — «меньше ходит, больше **слушает стоя**» (`GDD.md:28`). The flashlight is «почти бесполезен» — everything reflects in the puddles (`GDD.md:28`). **The player loses their best tool and the tension goes *down*, because the new tension is information, not reflex.** |
| **4.0 – 5.0**<br>04:00 – 05:00 | 04:00 – 05:00 | 2 | Hold the drying-shop floor | `Stalk` with a **tighter** acceptance radius `[PROPOSED]`, `Charge` bursts | **6** | The floor creaks (`GDD.md:28`: «под столами, в шкафах, за стеллажами»). Cover stops being a place and becomes a timed resource. |
| **5.0 – 6.0**<br>05:00 – 06:00 | 05:00 – 06:00 | 2 → 3 | Get to the tower / the window | `Wander` thins out; the last 60 s are the longest silence in the game `[PROPOSED]` | **9** | **The clock is now the antagonist.** `GDD.md:19`'s premise returns as a mechanism: something out there is keeping time, and it is not him. |
| **6.0**<br>06:00 | — | 2 win | **6:00 on the drying-shop floor** (`GDD.md:43`) | Disabled — `SetThreatEnabled(false)` (`GrandpaNightGameMode.cpp:117-120`) | **0** | `OnNightSurvived()` (`GrandpaNightGameMode.cpp:124`) |

**The 6 game hours are per-level `RealSecondsPerGameHour`; the table's "Clock (real)" column is `[PROPOSED]` and is only meaningful for Phase 2, which is the one phase the GDD gave a real duration to.** See §2.2.

**Phases 3 and 4 have no hour rows because the GDD specifies no duration for them** — `NOT IN GDD` (`BEAT_SHEET.md:257-258`, `CHASE_SPECS.md:406`). They are a **climb** (Tower) and a **hold** (Home), and they get the per-level durations in §2.2, not a 6-hour clock.

### 2.2 The 8-vs-6-minute conflict — **single authoritative answer**

**Two claims, quoted.**

GDD §2.5 (`GDD.md:43`), verbatim:
> **RU:** **Дожить:** фаза 1 — дойти до подъезда (любое время); **фаза 2 — реальные 8 минут до 6:00** (шкала ночи, часы на экране).
> **EN:** **Survive:** phase 1 — reach the entrance (any time); **phase 2 — real 8 minutes to 6:00** (night scale, clock on screen).

Code, verbatim:
```
GrandpaNightGameMode.h:33     float RealSecondsPerGameHour = 60.0f;
GrandpaNightGameMode.cpp:67    CurrentGameHour += DeltaSeconds / RealSecondsPerGameHour;
GrandpaNightGameMode.cpp:70    if (CurrentGameHour >= 6.0f)
GrandpaNightGameMode.cpp:72        FinishNight(true);
```
`6 game hours × 60.0 s/h = 360 s = 6.0 real minutes` (`GrandpaNightGameMode.h:31` even documents it: *"One real minute = one game hour by default (6-minute nights, FNAF pace)"*).

**The difference is 33 %.** `6 × 80.0 = 480 s = 8.0 min`.

#### **VERDICT — one answer, no hedging: GDD §2.5 wins. 8 minutes is the design of record.**

Three reasons, in order of weight:

1. **The GDD states it as a hard figure with a UI reason attached** — «реальные 8 минут», «шкала ночи, часы на экране». A clock that the player is expected to *read* needs enough real time to be read. Six minutes of a six-hour clock means each game minute is one real second; the hour labels move too fast to matter.
2. **A 33 % duration error is not a rounding error.** It is the difference between a night you can learn and a night you memorise.
3. **`60.0f` is documented as a default, not a decision** — the header comment calls it *"(6-minute nights, **FNAF pace**)"*, i.e. a starting point copied from the genre. It was never tuned. `80.0f` is not "more correct"; it is **the only number anyone wrote down as an intent.**

`BEAT_SHEET.md:135-138` reached the same verdict independently ("GDD §2.5 wins… `60.0f` is a round placeholder that was never tuned"). Adopted, not re-derived.

#### What the code must change to — **per level, and the change is one Blueprint, zero recompiles**

`RealSecondsPerGameHour` is `UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Night")` at `GrandpaNightGameMode.h:32-33`. **It is already per-level-editable with no C++ change.** Author per-level GameMode Blueprint children (the mechanism `LEVELS_TOWER_HOMEDAWN_SPEC.md` §4.3 already requires) and set:

| Level | `RealSecondsPerGameHour` | Real night length | Authority |
|---|---|---|---|
| `L_ParkNight` | **60.0** (unchanged) | 6:00, **but the clock does not award the win** — §2.3 | `GDD.md:43` says «любое время» = *any time*, i.e. no duration at all |
| `L_FactoryNight` | **80.0** | **8:00** | ✅ **`GDD.md:43`, verbatim** |
| `L_TowerNight` | **45.0** | 4:30 | `[PROPOSED]`, adopted from `LEVELS_TOWER_HOMEDAWN_SPEC.md` §2.7.1 |
| `L_HomeDawn` | **80.0** | **8:00** | `[PROPOSED]`, adopted from `LEVELS_TOWER_HOMEDAWN_SPEC.md` §3.7.1 — and it equals the GDD's own figure, so the "8 minutes" becomes a house standard rather than a one-off |

⚠ **The Park keeps 60.0 on purpose.** Do not "harmonise" it to 80.0. The GDD attaches the 8 minutes to **Phase 2 specifically** and says Phase 1 is «любое время» — the clock is on screen in Phase 1 as an *atmosphere* readout and a pacing tool for the level designer, not as a win condition. Changing it would invent a design constraint the GDD does not contain.

### 2.3 The standing-still win bug — **concrete fix, and it is a gate not a timer**

#### The bug, precisely

`GrandpaNightGameMode.cpp:70-73` awards the night to **any** player in **any** level as soon as `CurrentGameHour >= 6.0f`. There is no per-level gate. `GDD.md:43` says Phase 1's win is reaching the entrance door «(любое время)» — the clock is explicitly **not** the Phase-1 win condition. As written, it is.

**Reproduced by reading, not by running:** spawn in `L_ParkNight`, walk nowhere, do nothing for 360 s, and `FinishNight(true)` fires at `GrandpaNightGameMode.cpp:72`. **6.0 minutes of standing still wins Phase 1.** This also defeats the level designer: there is no way to build a 4-minute park experience, because minute 6 is a forced cut to credits.

#### The fix — `bClockAwardsWin` plus an explicit win trigger. Two members, no new class.

`GrandpaNightGameMode.h`, add to the **public** block:

```cpp
	/** False in levels where the clock is atmosphere, not the win condition.
	 *  GDD §2.5 (GDD.md:43): Phase 1 is won by "дойти до подъезда (любое время)".
	 *  Phase 2 is the only level where the clock is the win. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Grandpa|Night")
	bool bClockAwardsWin = true;

	/** Called by level content to win the night outright (the entrance door in
	 *  Phase 1, the drying-shop window in Phase 3, the gate in CHASE_1).
	 *  GDD.md:43, GDD.md:152, GDD.md:166. Level Blueprint calls this from a
	 *  trigger-volume overlap. Does nothing if the night is already over. */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Night")
	void AwardNightSurvived();
```

`GrandpaNightGameMode.cpp`, **one condition** at `:70`:

```cpp
	if (bClockAwardsWin && CurrentGameHour >= 6.0f)
	{
		FinishNight(true);
	}
```

`AwardNightSurvived()` is three lines and calls the existing private `FinishNight(true)` (`:113`), which already does the right thing — disables the threat (`:117-120`) and fires `OnNightSurvived()` (`:124`). **`FinishNight` sets `bNightOver = true` (`:115`) and `Tick` early-returns on it (`:61-64`), so it is idempotent for free.** No guard needed, but write one anyway; dead-simple is better than clever.

**Per-level wiring:**

| Level | `bClockAwardsWin` | Win trigger (level content) |
|---|---|---|
| `L_ParkNight` | **`false`** | `BP_Trigger_EntranceDoor` → `AwardNightSurvived()`. `NOT IN GDD` — the GDD states the win but never the trigger (`BEAT_SHEET.md:262`). `[PROPOSED]` |
| `L_FactoryNight` | `true` (default) | *(none — the clock is the win, per `GDD.md:43`)* |
| `L_TowerNight` | **`false`** | `BP_Trigger_DryingShopWindow` → `AwardNightSurvived()`. `GDD.md:152`: «Цель: пролезть в окно сушильного цеха» |
| `L_HomeDawn` | `true` (default) | *(none — 6:00, the door held, `GDD.md:156`)* |

#### Three things this fix must **not** do

1. **Do not gate `OnGameHourPassed` (`.h:65-66`, fired at `.cpp:76-84`).** It must keep firing in Phase 1 — `BEAT_SHEET.md:150` is right that `L_HomeDawn`'s dawn track rides on it. **Gate the win, not the hour callback.** (`BEAT_SHEET.md:150` says exactly this; adopted.)
2. **Do not make Phase 1 lossy-by-timeout.** The player who stands still has not won; they have not lost either. That is correct — see §2.4.
3. **Do not add a new class.** `LEVELS_TOWER_HOMEDAWN_SPEC.md` §4.3 is right that almost everything is a per-level `UPROPERTY`. Keep it that way.

#### 2.4 …and the companion defect: standing still is a *stalemate*, not a loss

With the win gate fixed, a player who stands still in the park gets nothing — and probably nothing at all, forever. **Grandpa's `Wander` cannot converge on a stationary target.** `GNThreat.cpp:228-232` picks a random point inside `WanderRadius = 1800` cm (`GNThreat.h:41`) = **18 m**, around his own `SpawnAnchor` (`GNThreat.cpp:48`). `L_ParkNight` is 120 × 120 m with a gazebo at the world origin. **A player in the far corner is 60+ m from a patch that is 18 m across. He will never find them.**

That is survivable but it is not a game: there is no pressure to ever move, and no reason to ever be afraid of standing still — which is the one thing GDD §2.1's СЛУШАЙ verb requires to be risky.

**`[PROPOSED]` — one fix, one line of intent:** `Wander` biases its random point toward **the player's last known noise location, or failing that the level's current objective marker**, before falling back to a pure random point in `WanderRadius`. Shape `[PROPOSED]`, per draw:

```
Pick 2 candidates: one pure-random in WanderRadius (as today),
                   one random in a 0.35*WanderRadius disc around
                   (bHasNoiseLocation ? LastKnownNoiseLocation : ObjectiveMarker).
Take the second with probability 0.5, the first otherwise.
```

Result: an idle player is found in a **geometrically shrinking** number of `Wander` cycles instead of never. GDD-consistent — `GDD.md:27` says «Дед уже вышел на свой обход»: he is on a *round*, and a round visits the places you must go. **It does not make the park safe; it makes it a place you cannot sit in.**

⚠ `ObjectiveMarker` does not exist. `[PROPOSED]`, BP-only, no C++: a `TargetPoint` per level, read once at `BeginPlay`. **Dependency:** a `TargetPoint` in `L_ParkNight`. `NOT IN GDD` — the GDD never names a patrol route.

---

## 3. Perception and stealth — the actual model

### 3.1 The one-paragraph version

**Grandpa has exactly one sense and it is a radius test.** `GNThreat.cpp:22-29` creates a `UAIPerceptionComponent` with **only** a `UAISenseConfig_Hearing` and **deliberately no sight config** (`Perception->SetDominantSense(UAISense_Hearing::StaticClass())`, `:29`, with the comment *"Hearing is Grandpa's world. Sight config intentionally absent"*). GDD-consistent — `GDD.md:24`: «Зрение почти отсутствует… белый туман» / *vision almost absent, white fog.*

There are **two** independent ways the flashlight acts on him, and they are implemented in two different places with two different geometries — see §3.3.

### 3.2 The gap table

| Input | Code location | Current value | Behaviour (what actually happens) | Should be | Gap |
|---|---|---|---|---|---|
| **Hearing radius** | `GNThreat.cpp:24`<br>`HearingConfig->HearingRange` | **4000 cm = 40 m** | UE semantics: a stimulus of loudness `L` is sensed iff `L × HearingRange ≥ Distance`, so **effective range = loudness × 4000**. Also gated by `HearingRange` as a hard cap. | **7273 cm** `[PROPOSED]` — see §3.4 arithmetic | 🟡 **40 m is the *cap*, not the walk range.** A walk (L=0.55) is sensed to **22 m**, not 40 m. The GDD's 40 m figure is unachievable at the current `HearingRange`. **Under-delivers by 45 %.** |
| **Hearing max-age** | `GNThreat.cpp:25`<br>`SetMaxAge(4.0f)` | **4.0 s** | A stimulus stays "currently sensed" for 4 s. | 4.0 s | ✅ **Fine.** Consistent with the 3.0 s Stalk→Charge silence window (`:393`) — 4 > 3, so a continuous emitter never reads as silence. **This is a correct interaction, not luck.** |
| **Hearing dominant sense** | `GNThreat.cpp:29` | `Hearing` only | Hearing wins every arbitration. | as-is | ✅ Correct. `GDD.md:24`. |
| **Hearing threshold — Stalk** | `GNThreat.h:43-45`<br>`StalkHearingThreshold = 0.3f` | **0.3** | **❌ DEAD. Never read.** `GNThreat.cpp:161-175` gates only on `Stimulus.WasSuccessfullySensed()` and **hard-codes `LastNoiseLoudness = 1.0f` at `:164`**, discarding the loudness the emitter so carefully computed. | 0.3, live — compare against `Stimulus.Strength` | 🔴 **Dead constant.** Its own comment says *"How loud a footstep must register before Grandpa starts stalking"* — that is a lie today. **Any** sensed event, however quiet, promotes `Wander → Stalk`. |
| **Hearing threshold — Charge** | `GNThreat.h:56-58`<br>`ChargeHearingThreshold = 0.75f` | **0.75** | **❌ DEAD.** Never read. `Charge` is reached by a *timer*, not a threshold — see next row. | 0.75, live | 🔴 **Dead constant.** |
| **Stalk → Charge trigger** | `GNThreat.cpp:392-398` | `StateTimer > 2.0` **AND** `Now - LastNoiseTime > 3.0` **AND** `!LastKnownNoiseLocation.IsZero()` | **Time-based, not loudness-based.** He charges because you went *quiet*, not because you were *loud*. | loudness OR time, per §3.5 | 🔴 **The 0.75 threshold has nothing to wire into**, because no code path even looks at loudness at the decision point. |
| **`LastKnownNoiseLocation.IsZero()`** | `GNThreat.cpp:394` | — | If the last noise was reported at world **(0,0,0)**, he will **never** escalate `Stalk → Charge` for it. And `Wander` explicitly zeroes the variable after 16 s (`:382`). | `bHasNoiseLocation` bool | 🔴 **Latent safe-spot at the world origin.** `L_ParkNight`'s gazebo is at origin. A player standing on the gazebo while Grandpa is in `Stalk` is **permanently un-chargeable.** Fix: replace the `IsZero()` test with a `bHasNoiseLocation` flag set alongside the assignment (`:163`, `:186`) and cleared at `:382`. `[PROPOSED]`, ~4 lines. |
| **Footstep loudness — walk** | `GNCharacter.h:224-225`<br>`FootstepNoiseLoudness = 0.55f` | **0.55** | Emitted every `FootstepIntervalDistance = 120` cm (`:221-222`) while `GetVelocity().Size() > 40` (`:118`). | 0.55 | ✅ Fine as a number; the *cadence* is the issue — see §3.4. |
| **Footstep loudness — crouch** | `GNCharacter.h:228-229`<br>`CrouchedNoiseMultiplier = 0.45f` | **0.45** | 0.55 × 0.45 = **0.2475** per event, i.e. **2.222× quieter.** | as-is | ✅ **Precision note, and it is a *good* result:** the "2.2×" is `1/0.45` — a **code-derived** figure, **not** a GDD number (`GDD.md:40` says only «Тихо двигайся (WASD, крадучись — C)»). **And because the emission interval is a fixed _distance_ (120 cm, `:221-222`) and not a fixed time, the event rate per metre travelled is _identical_ for both gaits — 100 cm / 120 cm = 0.8333 events/m either way.** So **the per-metre ratio is also exactly 2.222×**, and the 2.2× figure is true at *every* normalisation that matters (per event, per step, per metre). ⚠ **The per-*second* ratio is 4.85× (1.10/s walking vs 0.227/s crouched) but that number is meaningless** — it is mostly measuring the fact that crouch is slower. **Never quote 2.2× as "per second."** The one real casualty of a distance-based interval is **cadence, not loudness:** a step every 0.50 s at a walk (120 BPM — unnaturally fast for an 11-year-old) versus 1.09 s crouched. |
| **Footstep loudness — sprint** | `GNCharacter.h:169-172`<br>`SprintNoiseLoudnessMultiplier = 3.0f` | **3.0** | 0.55 × 3.0 = **1.65**. Effective range 1.65 × 4000 = **66 m**, not the GDD's 120 m. | 3.0 | ✅ **The multiplier is exactly right** — `GDD.md:40`'s «120 м» / «40 м» = 3.0, and the C++ header says so. 🟡 Only the *absolute* is short, and it is short in `HearingRange`, not here. |
| **Footstep cadence** | `GNCharacter.h:221-222`<br>`FootstepIntervalDistance = 120.0f` | **120 cm** | Fixed **distance**, not fixed time. At walk 240 cm/s that is a step every **0.50 s**. At crouch 110 cm/s, one every **1.09 s**. | 120 cm | 🟡 `[PROPOSED]` 85 cm → 0.35 s at walk, 0.77 s at crouch — a plausible cadence for an 11-year-old is ~0.4 s at a walk. **Do not change this casually** — it changes the *rate* of `Wander → Stalk` opportunities, i.e. how often the player is caught out, and the loudness ratio is unaffected (§3.2 crouch row). Marked because it is an untested lever, not a defect. |
| **Sprint gate** | `GNCharacter.cpp:137-142` | `bChaseActive && bSprintHeld && !bListening && !IsCrouched()` | Sprint is **structurally impossible** outside a chase, and is refused while listening or crouched. | as-is | ✅ **Correct and deliberate.** `GDD.md:166`: «Shift **только в chase**». `CHASE_SPECS.md:281-287` adopts the C++ header's own scoping note. **Do not add a second path.** |
| **Flashlight — visual** | `GNCharacter.cpp:32-40` | inner cone **7.0°**, outer **13.5°**, atten radius 2800, intensity 26000 | A real `USpotLightComponent` with shadows. The **visible** spot is a 13.5° cone. | as-is | ✅ Note the mismatch: gameplay cone is 22°, visual is 13.5°. `GNThreat.h:68-72` is explicit that this is on purpose — *"the gameplay cone has to be wider than the visual one or aiming feels like it lies to the player."* **Correct call. Do not "fix" it.** |
| **Flashlight — beam test** | `GNThreat.cpp:330-332`<br>`FlashlightBeamDotThreshold = 0.925` (`GNThreat.h:74`) | **0.925 ≈ 22° half-angle** | 3D dot product of player forward vs. direction to Grandpa, **AND** `DistToPlayer < Player->GetFlashlightRange()` = **2400 cm = 24 m** (`GNCharacter.h:142`). Exposure accumulates; decays at 1× per second when the beam leaves (`:359`). | as-is | ✅ **BUG-T1 is fixed.** Was `GetSafeNormal2D()` ×2 (flat, horizontal-only); now `GetSafeNormal()` (`:330`) — a 3D cone. The 0.925 threshold was **not** raised, correctly: the pre-existing value was already 0.925, and the header comment at `GNThreat.h:68-72` says *"0.925 is a ~22 deg cone and **is the value this test has always used**"*. `LEVELS_TOWER_HOMEDAWN_SPEC.md:760` proposed 0.94 — **that was written before the value was checked against the header, and 0.925 is the right answer.** Report the spec's 0.94 as superseded, not pending. |
| **Flashlight — lethal range** | `GNThreat.cpp:341-342` | `DistToPlayer <= 900` **AND** `VerticalDelta <= FlashlightVerticalLethalRange` | Both must hold. | as-is | ✅ **BUG-T1 fully fixed**, and bit-identical to the old behaviour at the defaults: `900 == 900` (`GNThreat.h:66` vs `:83`), so the vertical term can never reject on Park/Factory. `GNThreat.cpp:338-340` documents exactly this. **The "aim down a shaft and die" hole is closed by the Tower setting `FlashlightVerticalLethalRange < 420` (deck pitch).** |
| **Flashlight — scare** | `GNThreat.cpp:350-355`<br>`FlashlightScareTime = 1.2f` | **1.2 s** of continuous beam beyond lethal range → `Retreat`. | as-is | ✅ |
| **Flashlight — retreat** | `GNThreat.cpp:252-268`, `GNThreat.h:95` `RetreatDistance = 2400` | 24 m away | **BUG-T2 fixed**: a 3-step ladder `1.0 / 0.5 / 0.25 × RetreatDistance` (`GNThreat.cpp:283`) with a **distance-from-desired ≤ `RetreatNavSnapRadius` (200 cm)** reject (`:296`) so a projection that landed on the deck above is refused. If all three fail, **no move request is issued at all** (`:260-267`) — he keeps his previous request instead of freezing. | as-is | ✅ **Correct, and the "issue nothing" branch is the right instinct.** One residual: while `Retreat` with no valid move, he is at `StalkSpeed` (`:141`) with `StopMovementImmediately` not called — he may still drift. ⚠ Minor; test it on the Tower before the chase. |
| **Flashlight — the click** | `GNThreat.cpp:178-189` | — | A toggle-on while in `Wander` sets `LastKnownNoiseLocation = PlayerLocation` **unconditionally**: no loudness, no threshold, no distance, no rate limit. | as-is or gated | 🟡 **A deliberate free tell** — *"A click in the dark is also a sound — give away a soft position."* (`:185`) GDD-consistent. ⚠ **But it is the only stimulus in the game that is not a `ReportNoiseEvent`**, so it bypasses `HearingRange` entirely — the player is located from any distance, including across the 120 m map. **Recommend** gating it on `bInBeam`-adjacent proximity `[PROPOSED]` (e.g. `DistToPlayer < 2000`), otherwise the flashlight is a telepathy button. `NOT IN GDD`. |
| **Sight** | `GNThreat.cpp:28-29` | **none** | No `UAISenseConfig_Sight` is ever created. | none | ✅ Correct. `GDD.md:24`. `GNThreat.h:33-35`'s comment says the `StimuliSource` exists *"for future sight"* — **that is a TODO in shipped code** and should either be implemented or the comment removed, per the project rule against dead code (`AGENTS.md` §5). |
| **Puddle masking** | — | **absent** | `GDD.md:40`: «Лужи (уникальная механика дождя) — динамический шум: ливень маскирует шаги (**порог слышимости падает**), но собственная лужь под ногами звенит». | surface-aware emission | 🔴 **`NOT IN CODE` and `NOT IN GDD` beyond that one sentence.** Needs a puddle volume that (a) lowers the *threshold* and (b) raises *this player's* emission. Both of the knobs the GDD names are the two knobs that are currently dead (§3.2 rows 5–6) — **so wiring the loudness axis is also a prerequisite for the GDD's signature rain mechanic.** |

### 3.3 The flashlight dilemma, exactly as implemented

`GNThreat.cpp:320-365` is the whole FNAF4 core. Read in this order, every frame:

1. `Player->IsFlashlightOn()` false → `FlashlightExposureTimer = 0` (`:364`) and the entire block is skipped.
2. `bInBeam` = **3D** dot > 0.925 **AND** `Dist < 2400` (`:331-332`).
3. If `bInBeam`: `FlashlightExposureTimer += Δt` (`:336`).
4. If `bInBeam` **and** `Dist ≤ 900` **and** `|Δz| ≤ FlashlightVerticalLethalRange` → **`Attack`, instantly** (`:341-349`).
5. Else if `bInBeam` and `ExposureTimer ≥ 1.2` → **`Retreat`** (`:350-355`).
6. If not `bInBeam`, the timer decays at Δt/s, floored at 0 (`:359`).

**So the dilemma is real and correctly shaped:** 9 m is death, 9–24 m is a 1.2 s window to make him leave, beyond 24 m the beam does nothing at all. **The 24 m outer bound is `FlashlightRange`, and it is a hard cliff** — swinging the light 1 cm further does nothing, 1 cm nearer starts the exposure clock. That cliff is the "aiming feels like it lies to the player" problem `GNThreat.h:68-72` is worried about, one axis out.

`[PROPOSED]` soften the cliff by fading the effective beam dot threshold with distance rather than cutting at 24 m — but **mark it as a tuning nicety, not a defect, and do not ship it before the core is verified.** There is a bigger fish, below.

### 3.4 🔴 The loudness-axis question — **recommendation: WIRE IT. Do not delete the thresholds.**

The brief asks for one of two answers. **It is (a), and I can show that (b) is not a close call.**

#### Why (b) — deleting the two thresholds — is wrong

**The two thresholds are the only thing that can make crouch mean anything.**

Today: crouch emits 2.22× quieter per event (`GNCharacter.h:229`). Grandpa's response to a walk and a crouch is **byte-identical**, because `GNThreat.cpp:161-175` tests only `WasSuccessfullySensed()` and then overwrites the loudness with `1.0f` at `:164`. **So crouching currently buys the player nothing at all.** GDD §2.2's «Тихо двигайся» — *move quietly* — is, in the shipped build, **not implemented**. The game's headline stealth verb is inert.

Delete the thresholds and it stays inert **forever**, and the fix stops being possible without re-adding them. The thresholds are the seam.

**And the loudness axis is the prerequisite for the GDD's own rain mechanic.** `GDD.md:40`: «ливень маскирует шаги (**порог слышимости падает**), но собственная лужь под ногами звенит» — *the downpour masks footsteps (**the hearing threshold drops**), but the puddle under your own feet rings.* **A threshold that is never read cannot drop.** The signature mechanic of the game's only level mechanic is blocked behind this exact wire.

#### The arithmetic, and the exact `HearingRange` that delivers the GDD's numbers

UE's hearing model is `sensed iff loudness × HearingRange ≥ distance` — i.e. **effective range = loudness × `HearingRange`**, additionally capped by `HearingRange` itself.

| Gait | Loudness | Effective range at `HearingRange = 4000` | GDD says | Effective range at **`HearingRange = 7273`** `[PROPOSED]` | Match? |
|---|---|---|---|---|---|
| Crouch | 0.55 × 0.45 = **0.2475** | 9.9 m | *(silent)* | **18.0 m** | — |
| **Walk** | **0.55** | **22.0 m** | **40 m** (`GDD.md:40`) | **40.0 m** | ✅ **exact** |
| **Sprint** | 0.55 × 3.0 = **1.65** | 66 m | **120 m** (`GDD.md:40`) | **120.0 m** | ✅ **exact** |

`4000 / 0.55 = 7272.7` → **`HearingRange = 7273.0` cm.** Check: `0.55 × 7273 = 4000` ✅ and `1.65 × 7273 = 12000` ✅.

**This is a single-property change that delivers both of `GDD.md:40`'s hard numbers exactly, and it changes nothing else** — `FootstepNoiseLoudness`, `CrouchedNoiseMultiplier` and `SprintNoiseLoudnessMultiplier` are all already correct and all already `[PROPOSED]`-or-cited in the C++ header. The GDD's *ratios* (2.22× crouch, 3.0× sprint) are preserved by construction.

#### ⚠ The one real cost, stated honestly: **it changes `L_ParkNight`.**

Walk range goes 22 m → 40 m on a 120 × 120 m flat map. **That is a shipped level's feel, changing by 82 %.** `CHASE_SPECS.md:336-342` flags the same class of cost for the 3D beam cone and says the honest thing to do is *"re-smoke-test `L_ParkNight` after the fix."* Agreed — with two mitigations:

1. **The 3.0× multiplier is not currently doing anything, so the *relative* danger of sprinting is unchanged.** Today walk and sprint are equally fatal to the AI. After the change, walk = 40 m and sprint = 120 m, and `SprintNoiseLoudnessMultiplier` becomes the difference between a mistake and a catastrophe. **The Park gets a proper risk gradient, not just more risk.**
2. **`WanderRadius` is 18 m (`GNThreat.h:41`) and the park is 120 m across.** A 40 m hearing range is ~2.2× his patrol patch, so it roughly doubles the chance a patrol intersects you. Combined with §2.4's objective bias, the Park becomes genuinely tense rather than genuinely empty. **That is the direction the design wants** (`GDD.md:27`: the player should feel *curiosity, not safety* — `BEAT_SHEET.md:163`).

#### Delivery order — **three separable steps, so no step leaves a shipped level in an unverified state**

| Step | Change | Behaviour delta | Requires |
|---|---|---|---|
| **1** | Promote `HearingConfig` from `UPROPERTY()` private (`GNThreat.h:164-165`) to a visible/editable config, **or** add `UPROPERTY(EditAnywhere) float HearingRange = 4000.0f` and push it into `HearingConfig` in `BeginPlay`. **Keep the default 4000.** | **ZERO.** | Recompile. Unblocks the designer and step 3. **Do this first — it is a prerequisite and it changes nothing.** |
| **2** | In `GNThreat::OnPerceptionUpdated` (`.cpp:161-175`), store the real loudness — `LastNoiseLoudness = Stimulus.Strength` — **delete the hard-coded `= 1.0f` at `:164`** — and gate the promotions on the two live thresholds: `Wander → Stalk` requires `LastNoiseLoudness >= StalkHearingThreshold`, `Retreat → Stalk` likewise. Add the `ChargeHearingThreshold` gate to the `Stalk → Charge` branch at `:392-398`. | **`L_ParkNight` feel changes: crouch now works, sprint now dominates.** Walk at 0.55 is still comfortably over 0.3, so ordinary walking still stalks. **This step alone delivers the GDD's stealth verb.** | Recompile. **Re-smoke `L_ParkNight`.** |
| **3** | Set `HearingRange = 7273.0` **on `BP_Threat` only**, after step 2 is verified. | 22 m → 40 m walk. | Editor. **PIE-measured, not argued** — see §10. |

⚠ **Step 3 is a *deliberate, scoped* change to `L_ParkNight`, and it must be logged as one.** The C++ header's own comment (`GNCharacter.cpp:336-342`) is right that this was deliberately left out: *"an untested change to a shipped level, so it is left for a deliberate pass, not smuggled in here."* **This document is that deliberate pass.** I am authorising it, and the honest cost is a re-tune of `WanderRadius` afterwards (`GNThreat.h:41`, currently 1800) if 40 m proves too hot.

⚠ **Do NOT do step 3 and the loudness wiring in the same commit.** They are separable, separately verifiable, and a bug in one will be blamed on the other. `AGENTS.md` §5: *"Серебряных пуль нет… провал валидации → чинить корень, не Suppress."*

#### The consequence nobody has written down: **sprint will now always aggro — and that is correct**

`CHASE_SPECS.md:145-168` §3 does this arithmetic and asks the right question:

> **1.65 > 0.75. Every single sprint step is, by the code's own thresholds, a Charge trigger.** *Is that intended?*

**`CHASE_SPECS.md` explicitly invited a decision and left it open. Here it is: YES, deliberately, and it is right.**

- `GDD.md:40` calls running «**почти самоубийство**» — *almost suicide*. A sprint that Grandpa politely walks toward is not what the sentence says.
- A chase you can start and stop at will is not a chase.
- The GDD's 3.0× multiplier **exists** to make sprint categorically worse, not marginally. If sprint only sometimes aggros, the multiplier is decoration.

**Adopting "sprint always aggros" therefore settles `CHASE_SPECS.md` §4.4 for free: the chase break cannot be acoustic.** `CHASE_SPECS.md:244-250` already proposed the answer — *the break must be **geometry**, not perception* — and I adopt it unchanged, because it is the only break that survives a nearly-blind antagonist (`GDD.md:24`) and a 40 m floor. The tower's break is the iron deck; `CHASE_1`'s break is the factory gate. **Both already exist in the design. Neither was written down as the break. This paragraph is the writing-down.**

### 3.5 What "should be" looks like after the wire, as a single table

This is the target the AI tunes against. `[PROPOSED]` on every row; none of it exists yet.

| Stimulus | Loudness emitted | He hears it at | State effect (post-wire) |
|---|---|---|---|
| Crouch step | 0.2475 | 18 m | below 0.3 → **he does not notice** unless he is already `Stalk` and within his `HearingRange` |
| Walk step | 0.55 | 40 m | ≥ 0.3, < 0.75 → **`Wander → Stalk`**, creep to the spot |
| Sprint step | 1.65 | 120 m | ≥ 0.75 → **`Wander/Stalk → Charge` immediately** |
| Flashlight click | *(bypasses the sense — §3.2)* | **∞ (unbounded)** | `Wander → Stalk` at the player's exact position |
| Under a downpour | × `RainMask` `[PROPOSED] 0.55` on the **threshold**, not the loudness | ×0.55 on all of the above | rain is a *global* difficulty reducer; puddles are a *local* aggro spike |
| Standing in a puddle | × `PuddleBell` `[PROPOSED] 2.2` on loudness | ×2.2 | the GDD's own numbers, applied to the one surface that deserves them |

⚠ **This table is the deliverable of §3.4 step 2 + the rain work. It is a target, not a description.** Nothing in it is in the build. `RainMask`/`PuddleBell`/`bHasNoiseLocation`/`ObjectiveMarker` are `[PROPOSED]` and do not exist.

---

## 4. The 5-state AI machine

### 4.0 What has already been fixed since the level spec was written

`LEVELS_TOWER_HOMEDAWN_SPEC.md:754-764` §4.4 named three defects. **All three are fixed in the current `GNThreat`.** The spec is stale on all three; corrected here.

| Bug | Spec's demand | Current state | Cite |
|---|---|---|---|
| **BUG-T1** flashlight above the deck = instant kill | 3D cone + a height gate | ✅ `GetSafeNormal()` 3D cone at `:330`; `FlashlightVerticalLethalRange = 900` default (`:83`), tested at `:342`; `FlashlightBeamDotThreshold = 0.925` (`GNThreat.h:74`) | `GNThreat.cpp:330-342` |
| **BUG-T2** retreat to an unreachable point = 8 s frozen in your face | clamp the retreat destination | ✅ 3-step distance ladder `{1.0, 0.5, 0.25}` (`:283`) + reject-if-too-far `≤ RetreatNavSnapRadius` (`:296`) + **issue nothing** if all fail (`:260-267`) | `GNThreat.cpp:272-304` |
| **BUG-T3** stalk acceptance radius wider than a deck | make it a tunable, set ~120 on the Tower | ✅ `StalkAcceptanceRadius = 440.0f` as an `UPROPERTY(EditAnywhere)` (`:53-54`), consumed at `:238`. **The 440 default "reproduces today's Park/Factory value exactly"** per the header's own comment, so Park/Factory are bit-identical | `GNThreat.h:47-54`, `GNThreat.cpp:238` |

⚠ **One more guard, undocumented in the spec:** `GNThreat.cpp:54-57` wraps the perception delegate in `if (!Perception->OnTargetPerceptionUpdated.IsAlreadyBound(this, &AGNThreat::OnPerceptionUpdated))`. This closes the 15.09 `Ensure` crash (`InvocationList[ CurFunctionIndex ] != InDelegate`, `ScriptDelegates.h:1551`) caused by a Blueprint reinstance during a PIE recompile. **It is compiled (`AGENTS.md` §4 priority 1 item 1) and per `AGENTS.md` it is *still unverified in PIE*.** Treat it as unverified — see §10.4.

### 4.1 The state table

| State | Trigger (in) | Exit condition (out) | Speed | Noise *he* makes | Player counter | Current gap |
|---|---|---|---|---|---|---|
| **`Wander`**<br>«patrol, quiet» | `BeginPlay` (`:49`); `Stalk` after 14 s of nothing (`:387-391`); `Charge` after 12 s (`:402-405`); `Retreat` after `RetreatDuration` (`:410-413`) | `WasSuccessfullySensed()` (`:161`) → `Stalk`. **Or** `Dist ≤ 220` → **`Attack`** (`:368`). | **170 cm/s** (`:105`, applied `:119`) | his own footsteps, inaudible to himself | *stay still* | 🟡 **Never converges** (§2.4) and 🟡 **his patrol can pass 1 cm from you and kill you with no tell** (see §4.2). |
| **`Stalk`**<br>«heard something, creeping closer» | any sensed stimulus while `Wander` (`:167-170`); or while `Retreat` and past half the duration (`:171-174`) | silence > 3.0 s **and** `StateTimer > 2.0` **and** `!LastKnownNoiseLocation.IsZero()` → **`Charge`** (`:392-398`). 14 s cold → `Wander` (`:387-391`). `Dist ≤ 220` → `Attack` (`:368`). Flashlight ≥ 1.2 s at range → `Retreat` (`:350-355`). | **260 cm/s** (`:109`, applied `:123`) | deliberate creep — the GDD's «рывками» telegraph | *stop making noise*, or beam him | 🔴 **Per-frame `MoveToLocation` (`:238`)** — see §4.2. 🟡 **He is never silent, never "stands and listens"** — `GDD.md:28` says he does, in Phase 2. |
| **`Charge`**<br>«running at the player» | `Stalk` + 3 s silence (`:392-398`); *pending* the loudness wire (§3.4) | `Dist ≤ 220` → `Attack` (`:368`). 12 s with no catch → `Wander` (`:402-405`). | **520 cm/s** (`:113`, applied `:127`) — **2.17× walk, 1.3× sprint** | the `CHASE_1` heartbeat (needs a MetaSound that does not exist — `CHASE_SPECS.md:252-261`) | **run, on geometry, not on silence** (§3.4) | 🔴 **Per-frame `MoveToLocation` (`:244`)**. 🟡 **`AttackDistance = 220` is untuned for a 400 cm/s target** (`CHASE_SPECS.md:323`). |
| **`Attack`**<br>terminal | proximity (`:368`); lethal flashlight (`:347`); **`Stalk` acceptance is not an attack** | **none — terminal** | **0** (`:132` `StopMovementImmediately`) | the lunge, then `GDD.md:45`: white noise, red screen, silence, «дождь продолжается» on black | *nothing — you are dead* | 🟡 Fires `OnAttackLunge()` (`:133`), `GM->NotifyPlayerDied()` (`:136`), `OnStateChanged()` (`:151`) — **three separate hooks and the Blueprint must own all of them.** |
| **`Retreat`**<br>«blinded by light, fleeing» | beam exposure ≥ `FlashlightScareTime` = 1.2 s **beyond** lethal range (`:350-355`) | `StateTimer ≥ RetreatDuration` = 8 s → `Wander` (`:410-413`). A *new* noise past half the duration pulls him back to `Stalk` (`:171-174`). | **260 cm/s** (`:141` — reuses `StalkSpeed`) | none — he is shielding his face | *the 8 s is your window* | 🔴 **You can still die during `Retreat`** — the proximity kill at `:368` has no state guard. See §4.2. |

### 4.2 Three defects in the machine itself, that no upstream document has caught

These are the reason the loop is not playable **even with input bound**. They are all in `TransitionCheck`/`UpdateMovement` and all are provable by reading.

#### (a) 🔴 `Stalk` and `Charge` re-issue `MoveToLocation` **every single frame**

`GNThreat.cpp:236-239`:
```cpp
	case EGNThreatState::Stalk:
		// Creep toward the last heard noise, stop short — listen again.
		AIC->MoveToLocation(LastKnownNoiseLocation, StalkAcceptanceRadius);
		break;
```
`GNThreat.cpp:241-245` does the same for `Charge`. `UpdateMovement` is called from `Tick` unconditionally (`:202`), so this is **60 requests/second**, each resetting pathfinding.

**Consequence:** with a non-zero acceptance radius, each request that lands inside the radius returns `AlreadyAtGoal` and the path-following component goes `Idle`; the next frame re-issues. He therefore **hovers jittering on the `StalkAcceptanceRadius` boundary instead of creeping in and then stopping to listen** — the exact beat `GNThreat.h:47-52` documents (*"he listens again"*) and `GDD.md:28` describes in Phase 2. **The "stop short and listen" beat does not exist in the build.**

It also burns pathfinding every frame, and on the Tower it re-projects onto `RetreatNavSnapRadius`-scale geometry 60×/s.

`[PROPOSED]` fix — a latch, in the same shape as the `IsAlreadyBound` guard:
```cpp
	// Latch the move request. Re-issuing MoveToLocation every frame resets
	// pathfinding and makes a non-zero acceptance radius unreachable, so he
	// hovers on the boundary instead of arriving. Re-issue only on: a new
	// noise, an arrival, a failure, or a StaleMoveTimeout.
	UPROPERTY() bool bMoveIssued = false;
	UPROPERTY() float MoveIssuedTime = 0.0f;
	UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
	float StaleMoveTimeout = 3.0f;
```
Gate each `MoveToLocation` on `!bMoveIssued || (Now - MoveIssuedTime) > StaleMoveTimeout || bNoiseArrivedSinceIssue`; clear `bMoveIssued` on `EPathFollowingStatus::Idle` after a request, and set it on every successful request. **~12 lines. `[PROPOSED]`.**

#### (b) 🔴 The proximity kill is **not state-gated** — you can die while he is fleeing, and while he is wandering

`GNThreat.cpp:367-373`, verbatim:
```cpp
	// --- Proximity kill ---
	if (DistToPlayer <= AttackDistance)
	{
		// He found you in the dark. Night over.
		SetState(EGNThreatState::Attack);
		return;
	}
```
**No state test.** It runs in `Wander`, in `Stalk`, in `Charge` **and in `Retreat`.**

Three failures follow:

1. **You die while he is retreating.** The beam pushed him into `Retreat` (`:353`), he is turning away, and if the geometry is tight — or he was already inside 220 cm when the beam hit — you are killed by the same beam that saved you. **The flashlight dilemma's payoff is unreliable.** This is the single worst behaviour in the file.
2. **He kills you from `Wander` with no tell.** He is on an 18 m random patrol (`:228-232`) and happens to walk within 2.2 m. There is no stalk, no build-up, no audio cue — the encounter starts in its last frame. That is not horror, that is a coin-flip.
3. **It contradicts `GDD.md:45`'s own framing** — the death line is written as a *seen* moment (a face, a jumpscare). A `Wander` contact has no face, because you never saw him.

`[PROPOSED]` fix, two lines, preserving the GDD:
```cpp
	// Proximity kill. Guarded: while the beam is on him he is either being
	// scared off or already scared off, and dying to the light you are using
	// to survive is not a dilemma, it is a bug. A Wander contact is a
	// coin-flip with no build-up, so Wander escalates to Stalk instead.
	if (DistToPlayer <= AttackDistance)
	{
		if (State == EGNThreatState::Retreat
			|| (State == EGNThreatState::Wander && FlashlightExposureTimer <= 0.0f))
		{
			SetState(State == EGNThreatState::Retreat ? EGNThreatState::Retreat
			                                            : EGNThreatState::Stalk);
		}
		else
		{
			SetState(EGNThreatState::Attack);
		}
		return;
	}
```
Effects: `Retreat` becomes genuinely safe (the 1.2 s window is now a *window*, per `GNThreat.h:85-87`'s own intent); a `Wander` brush escalates to `Stalk`, which gives the 3 s tell the GDD's Phase 2 describes; `Stalk` and `Charge` proximity still kill instantly, which is the designed lethality. **Park/Factory delta: strictly fewer deaths, always with a tell.** Re-smoke. `[PROPOSED]`.

#### (c) 🟡 `Charge` → `Wander` is a **silent** give-up that keeps the player in danger with no reset

`GNThreat.cpp:401-405` — after 12 s in `Charge` he returns to `Wander` **and keeps his position**. The player's reward for escaping a charge is… nothing observable, and he is still 20 m away and still hunting. `GDD.md:45` has no line for this. `[PROPOSED]` fire `OnStateChanged` (already done, `:151`) and have the Blueprint play a *relief* breath — the beat is legible without a design change. **Blueprint-only, no code.** Low priority; note it so it is not discovered as a bug.

### 4.3 The state machine as a diagram, with the gaps marked

```
                       ┌──────────────────────────────────────┐
                       │                                      │
   (any stimulus) ──▶ WANDER ──(loudness ≥ 0.3, post-wire)──▶ STALK ──(3 s silence)──▶ CHARGE
        :161              ▲  │                                    │                      │
                          │  └──(beam ≥ 1.2 s, dist > 9 m)───────┘                      │
                     (14 s)│                                                    (12 s) │
                          │  ┌──────────── (beam ≥ 1.2 s, dist > 9 m) ───┐      (12 s) │
                    RETREAT ◀────────────────────────────────────────────────┘           │
                     8 s  │                                                          │
                          └──(new noise, past 4 s)──▶ STALK                             │
                                                                                        ▼
   ⛔ ATTACK ◀──(dist ≤ 2.2 m, NOT Retreat, NOT unlit Wander)──────────────────────  WANDER
   terminal       :368-373                                                                    ▲
   :132-138                                                                                  │
        ▲                                                                                    │
        └────(dist ≤ 2.2 m AND ≤ 9 m AND |Δz| ≤ 900 AND in beam)───────────────────────────┘
              :341-349   ← the 9 m death. This is the whole game.
```

**Gaps visible in the diagram and nowhere else:**
- `WANDER → STALK` has **no loudness test** (§3.2) — the arrow is unconditional.
- `STALK → CHARGE` is **time-driven, and refused at the world origin** (§3.2).
- Both move arrows **re-request every frame** (§4.2a).
- `⛔ ATTACK` is reachable from **every** state, including `RETREAT` and a lit `WANDER` (§4.2b).
- The flashlight `RETREAT` branch is checked **before** the proximity kill in the code (`:320-365` precedes `:368`), so the light *is* evaluated first — but the light only *acts* on the kill path when it is lethal, and the 1.2 s `Retreat` it earns at >9 m is then discarded by `:368`. **The ordering is right and the guard is missing.**

---

## 5. Stamina and breath — one pool, two spends

### 5.1 The two claims

GDD §12 (`GDD.md:168`), verbatim:
> **RU:** Стамина связана с дыханием (breath-hold система).
> **EN:** *Stamina is tied to the breath-hold system.*

GDD §2.4 (`GDD.md:42`), verbatim:
> **RU:** Укрытия (E): кусты/шкаф/под столом. В укрытии дыхание Игната слышно Деду, если тот в 3 м — зажми «задержать дыхание» (пробел), шкала воздуха.
> **EN:** *Cover (E): bushes/locker/under a table. In cover, Ignat's breathing is audible to Grandpa if he is within 3 m — hold "hold breath" (Space), air meter.*

**This is one sentence coupling two mechanics.** `CHASE_SPECS.md:217-227` §4.3 flags it and explicitly *declines* to resolve it: *"The GDD says shared. I am flagging the gap, not overriding the GDD."* Resolving it here.

### 5.2 What exists, and what it already gets right

`GNCharacter.h:156-172` + `GNCharacter.cpp:135-168`:

| Quantity | Value | Cite |
|---|---|---|
| Sprint pool | **6.0 s** | `GNCharacter.h:162` |
| Sprint speed | **400 cm/s** (1.67× walk) | `GNCharacter.h:158` |
| Walk speed | 240 cm/s | `GNCharacter.h:147`, applied `GNCharacter.cpp:47` |
| Crouch speed | 110 cm/s | `GNCharacter.cpp:48` |
| Recovery | **12.0 s** from zero, rate = `Pool / 12.0` = **0.5/s**, linear | `GNCharacter.h:167`, `GNCharacter.cpp:156-157` |
| Drain | 1.0/s — "one stamina unit is one second of sprint" (`:146-147`) | `GNCharacter.cpp:148` |
| Gate | `bChaseActive && bSprintHeld && !bListening && !IsCrouched()` | `GNCharacter.cpp:137-140` |
| Broadcast | quantised to 20 steps (`:162-167`) → `OnStaminaChanged(float)` | `GNCharacter.h:128-129` |

**`CHASE_SPECS.md` §2.4's 20-second arithmetic, which I am not changing, recomputed from the current source:**

```
t =  0.0 –  6.0 s   sprint   400 cm/s   pool 6.0 → 0.0     24.0 m
t =  6.0 – 18.0 s   walk     240 cm/s   pool 0.0 → 6.0     28.8 m
t = 18.0 – 20.0 s   sprint   400 cm/s   pool 6.0 → 4.0      8.0 m
                                     total    8.0 s sprint / 12.0 s walk = 60.8 m
```

**✅ `CHASE_SPECS.md:128-139` holds exactly. Nothing in this section changes it.**

### 5.3 The reconciliation — **[PROPOSED], and it adds exactly one number**

> **One pool. Sprint drains it at 1.0/s. Breath-hold drains it at 1.2/s. There is no second bar, no second pool, and no new state.**

`[PROPOSED]` **1.2** is the only new value in this section. Everything else is a consequence.

**Why 1.2 and not 1.0:**

| | Sprint | Breath-hold |
|---|---|---|
| Nominal hold from a full pool | 6.0 s | 6.0 / 1.2 = **5.0 s** |
| Loudness cost of that hold | ×3.0, 66 m audible, **Charge every step** | ×1.0 — he hears you *if he is inside 3 m* (`GDD.md:42`) |
| What you get | 24 m of ground | you survive a 5 s window at contact range |

**The 5.0 s is not arbitrary — it reconciles `LEVELS_TOWER_HOMEDAWN_SPEC.md` §2.7.4 exactly.** That spec asks for *"Breath-hold (GDD §2.4) — **5.0 s** max, 8.0 s full recovery"* out of thin air. **5.0 s falls out of the code for free** once the drain is 1.2×, and it needs no new constant to express.

**Why 1.2 rather than 1.0 (the actual design argument):** if breath-hold cost the same as sprinting, the player would never have a reason to prefer one, and the shared pool would be an inconvenience rather than a *decision*. At 1.2×, **holding your breath for 5 seconds costs exactly one full sprint** — the two spends become memorable units of the same currency. That is the coupling `GDD.md:168` asks for, expressed as a number a designer can hold in their head.

**Recovery is unchanged: 12.0 s, linear, from zero.** ⚠ **This diverges from `LEVELS_TOWER_HOMEDAWN_SPEC.md` §2.7.4's "8.0 s full recovery".** I resolve in favour of **12.0**, for one reason: **there is one bar, so there can be one recovery rate.** Two rates on one bar means the bar's meaning changes depending on which drain last emptied it, and the player cannot learn it. 12.0 is also the value both `GNCharacter.h:167` and `CHASE_SPECS.md:100` state, and `LEVELS_TOWER_HOMEDAWN_SPEC.md` §2.7.4 predates the C++ lane. **The 8.0 s figure should be treated as superseded.** Flagged, not silently dropped.

**The breath-hold drain condition** `[PROPOSED]`, and it is the whole mechanic:
```
breath-hold costs 1.2/s  iff  bBreathHeld  AND  bInHideVolume  AND  DistToGrandpa <= 300 cm
otherwise               0/s
```
- `bInHideVolume` — a `HideVolume` box the level places at every bush, locker and under-table (GDD §2.4 lists them; `GDD.md:27` names the park's: «кусты, беседка, туалет, карусель»).
- **300 cm = `GDD.md:42`'s «3 м», verbatim.** Not a tuned number. The GDD gives it.
- Holding Space **outside** a hide volume does nothing and shows nothing. `[PROPOSED]` — `GDD.md:42` ties the meter to cover specifically.

**Breath-hold's other two required effects** `[PROPOSED]`, both from `GDD.md:42` ("in cover, Ignat's *breathing* is audible to Grandpa if he is within 3 m"):
1. **While NOT breath-holding, inside a hide volume, within 300 cm → he hears you.** Loudness `[PROPOSED] 0.5` (just under `ChargeHearingThreshold` 0.75, over `StalkHearingThreshold` 0.3 — i.e. it *stalks* you, it does not charge you). This is what makes breath-hold a decision rather than a free pause. `NOT IN GDD` beyond "слышно".
2. **Forced exhale on failure:** letting the meter empty forces a **2.0 s** loud recovery breath at loudness `[PROPOSED] 1.0`. `NOT IN GDD`. `[PROPOSED]` — it is the only thing that stops "hold forever" being dominant, and it costs 2 s of the 12 s recovery, so the loop closes.

### 5.4 What the bar is, in one table — this *is* the HUD spec for §5

**One bar. Two skins. No second widget.** `GDD.md:42` says «шкала воздуха» (air meter) and `GDD.md:168` says stamina is tied to breath; a shared pool means a shared bar, and two bars would be a lie about the model.

| Property | Value | Why |
|---|---|---|
| Widget | `WBP_StaminaBar`, bottom-centre, 320 × 8 px `[PROPOSED]` | bottom-centre because the beam is centre-screen and the player must never occlude it |
| Source | `GetStaminaNormalized()` — `GNCharacter.h:87-88`, defined `GNCharacter.cpp:316-325` | ✅ **exists and is zero-safe** (`:319-322` returns 1.0 on a zero pool) |
| Update path | `OnStaminaChanged(float)` at 20 quantised steps — `GNCharacter.h:128-129`, fired `GNCharacter.cpp:162-167` | ✅ **exists**; the 20-step quantisation is the right call, do not raise it |
| Fill colour | `>0.5` white, `0.2–0.5` amber, `<0.2` red, `<0.2` + breath-holding = **pulsing at 2 Hz** `[PROPOSED]` | the pulse is the only "you are spending, not recovering" signal the player gets |
| **Hidden when** | `bChaseActive == false` **and** `bInHideVolume == false` | 🔴 **the bar must not be up in the base loop** — `GDD.md:166` scopes sprint to chases, so a permanent bar would advertise a verb the player does not have |
| Shown when | `bChaseActive` (stamina skin), **or** `bInHideVolume` (breath skin) | |
| **Value printed** | **none** | the GDD's horror is unread numbers; `GDD.md:42` asks for «шкала», a *scale*, not a readout |

### 5.5 The one honest caveat

`CHASE_SPECS.md:118` is right that the recovery **curve is `UNVERIFIED`** — `GNCharacter.h:164-167` says "refill the pool" without specifying linear vs. delayed. **The code is linear** (`GNCharacter.cpp:156-157`), and this document assumes linear because that is what is implemented. ⚠ **If the curve is ever changed, §5.3's 5.0 s hold does not move (it is drain-limited) but the player's felt cost of a mistake does.** That is the coupling to watch when tuning.

---

## 6. Movement constraints — 🔴 the `L_TowerNight` blocker

### 6.1 The three lines

`GNCharacter.cpp:47-52`, verbatim:
```cpp
	GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
	GetCharacterMovement()->MaxWalkSpeedCrouched = 110.0f;
	GetCharacterMovement()->bCanWalkOffLedges = false;
	GetCharacterMovement()->JumpZVelocity = 0.0f;
	GetCharacterMovement()->AirControl = 0.0f;
```

| Line | Value | Effect |
|---|---|---|
| `:50` | `JumpZVelocity = 0.0f` | **Ignat cannot leave the ground.** No jump exists. |
| `:51` | `AirControl = 0.0f` | Even with a jump, the arc is unaimable. |
| `:49` | `bCanWalkOffLedges = false` | **He cannot step off a ledge either.** He cannot descend, drop, or fall. |

**Together these three lines mean Ignat is a being who moves only in a horizontal plane at constant Z.** He cannot go up, down, or off anything.

⚠ **This corrects `LEVELS_TOWER_HOMEDAWN_SPEC.md` §2.8**, which states *"**`bCanWalkOffLedges=false` is on Grandpa only**; the player has no such guard, so the navmesh is the safety rail"* — and then builds an entire navmesh-inset strategy on the belief that the player can fall off a deck edge. `CHASE_SPECS.md:415` caught the same error independently. **The player has the guard. The player cannot fall. The level spec's "navmesh is the safety rail" reasoning for the Tower is invalid as written.**

### 6.2 What it costs, level by level

| Level | Jump-gaps in the design | What happens today | Severity |
|---|---|---|---|
| `L_ParkNight` | 0 | **None.** 120 × 120 m, flat (`CHASE_SPECS.md:141`). | 🟡 cosmetic |
| `L_FactoryNight` | 0 per GDD (`GDD.md:28`: under tables, in lockers, behind shelving — all same-floor) | **None.** | 🟡 cosmetic |
| `L_TowerNight` | `LEVELS_TOWER_HOMEDAWN_SPEC.md:400`: gaps **≤ 2.2 m**, «**один** gap per route exceeding standing jump range so the player must find a ladder» — i.e. **every gap is a soft-lock, and the whole level is a soft-lock** | A 2.2 m gap with `JumpZVelocity = 0` **is not a jump, it is a wall.** `bCanWalkOffLedges = false` removes the "just step off" fallback. The Tower is **unbuildable**, not merely untuned. | 🔴 **BLOCKER** |
| `L_HomeDawn` | 0 | **None.** Interior, single floor. | 🟡 cosmetic |

`CHASE_SPECS.md:174-201` §4.1 reached this and called it *"the hardest blocker in todo #9 and it is on nobody's list."* Agreed and extended: **it is also a blocker on `L_HomeDawn`'s finale staging** if any of `SEQ_CS_FINALE` needs Ignat at two heights.

### 6.3 The options, with the gameplay cost of each

| Option | Change | Gameplay cost | Verdict |
|---|---|---|---|
| **A — jump, no air control** | `JumpZVelocity = 450.0`, `AirControl = 0.0` | Jumps become a **fixed parabola** — a commitment, not an aim. *GDD-consistent:* `GDD.md:167`'s «прыгает по настилам» is a commitment. But an unaimed arc over a 1.5 m fall-kill is frustrating, and a player who mistimes has no recovery. | 🟡 viable, second choice |
| **B — jump + air control** ✅ | `JumpZVelocity = 450.0`, `AirControl = 0.30`, `bCanWalkOffLedges = true` | Jumps become **aimable**, which is what `LEVELS_TOWER_HOMEDAWN_SPEC.md:400` assumes when it says gaps are *"aimed jumps across decking"*. **The cost is honest and it is the point:** air control lets the player rescue a bad jump, which *softens* the 1.5 m fall-kill. **Counter it by making the decks unforgiving, not the jump unforgiving** — the Tower's decks are grating over a 20 m drop (`LEVELS_TOWER_HOMEDAWN_SPEC.md` §2.2), so the fall is what punishes, not the arc. | ✅ **recommended** |
| **C — redesign the gaps** | All gaps ≤ standing step; verticality by ladders only | 🔴 **Removes a stated GDD beat** — `GDD.md:167` «Игнат **прыгает по настилам**». `GDD.md:152`'s tower is *about* the decking. **I am not choosing this.** Listed for completeness because `CHASE_SPECS.md:174` presents it as an alternative; it is a design change, not a tuning change, and the GDD is the design of record. | ⛔ rejected — contradicts the GDD |
| **D — B without `bCanWalkOffLedges`** | `JumpZVelocity`, `AirControl`; leave the ledge guard `false` | Jumps work; **falls are impossible**, so the 1.5 m fall-death has nothing to fire on, and `bCanWalkOffLedges = true` (needed for the death to be reachable by walking) stays off. **The fall-death mechanic exists only as a "jump short" punishment.** Cheaper, safer, and it *weakens* `GDD.md:167`'s «падение = смерть». | 🟡 viable fallback if the ledge guard proves load-bearing for Park/Factory |

**Recommendation: B.** And note the two options are not exclusive with respect to the ledge guard — B-with-ledge-guard-`false` is D, and §6.5 makes that call separately.

### 6.4 The jump number, and the reason it is not arbitrary

`CHASE_SPECS.md:198` deliberately declined to name a value: *"I am not going to put a final number here — a jump arc is one of the few things in this project that genuinely must be tuned in PIE, not on paper."*

**I have a reason that paper can answer, and it is a coupling nobody has noticed.**

UE's ballistic model: airtime `t = 2 × JumpZVelocity / |GravityZ|`, with `GravityZ = -980` (UE default, **not overridden in this project — `UNVERIFIED**, no `Config/` read this session). Horizontal reach = `t × horizontal speed`.

**The coupling: if a jump needs a sprint, then every jump is a `Charge` trigger.** After the loudness wire (§3.4), `SprintNoiseLoudnessMultiplier = 3.0` makes a sprinted step loudness 1.65 > `ChargeHearingThreshold` 0.75 — **a Charge, every step, unconditionally** (§3.4, and `CHASE_SPECS.md:156`). So a sprint-jump is not "loud", it is **the single most dangerous act in the game**, on a level where `GDD.md:152` is explicitly about being quiet.

**Therefore: a Tower gap must be clearable at a WALK.**

```
target: walk-jump clears the 2.2 m design gap  (LEVELS_TOWER_HOMEDAWN_SPEC.md:400)
walk speed = 240 cm/s (GNCharacter.h:147)
  t        = 220 / 240                       = 0.9167 s
  JumpZVelocity = 0.9167 × 980 / 2          = 449.2 cm/s
```

| `JumpZVelocity` | Airtime | Walk-jump reach (240) | Sprint-jump reach (400) | Verdict |
|---|---|---|---|---|
| 0.0 *(today)* | 0 | **0** | **0** | 🔴 the bug |
| 420.0 (`CHASE_SPECS.md:198`'s low end) | 0.857 s | 2.06 m | 3.43 m | 🟡 **2.2 m needs a sprint** → every jump is a Charge |
| **450.0** `[PROPOSED]` | **0.918 s** | **2.20 m** ✅ | **3.67 m** | ✅ **exactly the design gap at a walk** |
| 500.0 | 1.020 s | 2.45 m | 4.08 m | 🟡 overshoots; gaps stop mattering |

**`JumpZVelocity = 450.0`, `AirControl = 0.30`.** Both `[PROPOSED]`. The 450 is derived, not guessed: it is the smallest value at which the level spec's own 2.2 m design gap is a **walk**-jump, and the sprint-jump at 3.67 m remains available for the "desperate act" the spec's prose implies.

⚠ **Apex height** at 450 is `450² / 1960` = **1.03 m.** So Ignat can jump *onto* a 1.03 m ledge, not over one. **Every step up in the Tower must be ≤ 1.0 m or be a ladder.** `LEVELS_TOWER_HOMEDAWN_SPEC.md` §2.8 already sets `Agent max step height = 35 cm` for the navmesh — **the player's body and the navmesh disagree about what a step is, and the gap between 35 cm and 103 cm is a band the player can walk up but the navmesh cannot.** `[PROPOSED]` for the Tower: **either** keep every physical step ≤ 35 cm (and use ladders for the rest), **or** raise the navmesh `Agent max step height` to 100 cm for the Tower. **Do not leave it at 35 cm and build 60 cm stairs — the player will walk up stairs the AI cannot path, and Grandpa will visibly fail to follow.**

⚠ **`GravityZ` is `UNVERIFIED`.** If any `Config/*.ini` overrides it, every number in this section scales. **Verify before tuning** (§10.6, §12).

### 6.5 The Space-key collision — and the fix that costs nothing

GDD §2.4 (`GDD.md:42`) binds **Space** to breath-hold. GDD §12/§2.2 need **a jump key** for `«прыгает по настилам»`. **`GNCharacter.cpp:90-95` maps F / Ctrl / C / Shift and no jump key at all** — there is no conflict *today* only because there is no jump.

Three ways out:

| | Approach | Cost |
|---|---|---|
| i | Jump = Space, breath-hold = a different key | 🔴 **Breaks the GDD.** `GDD.md:42` names Space. Not available. |
| ii | Both on Space, disambiguated by hold duration | 🟡 mushy, unlearnable under pressure, and a horror game is exactly when the player cannot learn. Rejected. |
| iii ✅ | **Both on Space, disambiguated by the volume** — the pawn is inside a `HideVolume` or not | ✅ **zero cost, and it is already UE's idiom** |

**iii, concretely:** `Space` is bound to a `JumpAction` **and** to a `BreathHoldAction`. `BreathHoldAction` only consumes the press when `bInHideVolume`; `JumpAction` only when **not** `bInHideVolume` and `bCanJump`. The switch is `ACharacter::bCanJump`, set false by the `HideVolume`'s Begin/EndOverlap. **One boolean, both verbs, no heuristic, and the semantics are free:** *you cannot jump while hiding, because you are hiding.* `[PROPOSED]`, no new input asset required.

### 6.6 What the fall-death needs

`LEVELS_TOWER_HOMEDAWN_SPEC.md` §2.7.4: *"any drop > 1.5 m = death. GDD §12 is explicit: **нет fall-damage curve**."* `GDD.md:167`: «падение = смерть».

`[PROPOSED]`, cheapest correct implementation — **no fall-damage curve, no `KillZ` per deck:**
```
OnMovementModeChanged(MOVE_Falling → MOVE_Walking):
    if (|StartFallZ − CurrentZ| > 150 cm)  →  TriggerDeath()
```
15 lines, no new asset, per-level agnostic, and it uses the existing `TriggerDeath()` (`GNCharacter.cpp:356-379`) which already disables input (`:366`), kills the flashlight (`:368`) and calls `GM->NotifyPlayerDied()` (`:374`) — **the entire death path already exists and is correct.** §8.

⚠ **Requires `bCanWalkOffLedges = true`** (option B) or a jump. With option D there is no fall to measure and the 1.5 m rule never fires. **Decide B-vs-D before building any deck.**

---

## 7. Interactables

### 7.1 The three that work, or nearly

| System | Status | Spec | Dependencies | Risk |
|---|---|---|---|---|
| **Flashlight (F)** | ✅ **BUILT and correct** | Toggle. `GNCharacter.cpp:212-239`; intensity 26000 (`GNCharacter.h:138`), atten 2800 (`:137` via `.cpp:37`), cones 7°/13.5° (`.cpp:38-39`), shadows on (`.cpp:40`). Forcing off on listen (`.cpp:250-253`). Notifies the GameMode (`.cpp:230-236`). | — | 🟢 **Low.** One gap: **there is no battery.** `GDD.md:41` — «Фонарь мигает при разряде (**батарейки собираются по уровню**) — экономь» — *the flashlight flickers as it drains (batteries are collected per level) — economise.* **Not in code at all.** See §7.2. |
| **Listen (Ctrl hold)** | ✅ **BUILT, no visual** | Hold `LeftControl` (`GNCharacter.cpp:91`) → `SetListening(true)` (`:241-262`). **Forces the flashlight off** (`:250-253`) and **`StopMovementImmediately`** (`:256-259`). Any move input breaks it (`:191-194`). | — | 🟡 **Medium, and the risk is that it looks broken.** `GDD.md:39`: the world «сужается» — the screen darkens at the edges, Grandpa's steps get *louder and directional*. **`bListening` is a bool and nothing renders it.** `IsListening()` exists (`GNCharacter.h:60-61`) and `OnListeningChanged(bool)` exists (`:117-118`) — **the hooks are complete and only the widget is missing.** A player holding Ctrl today sees literally nothing happen except that W stops working. **That reads as a bug, and it is the loop's first verb.** |
| **Crouch (C)** | ✅ **BUILT** | Tap-toggle, `GNCharacter.cpp:274-284`. Speed 110 (`.cpp:48`), noise ×0.45 (`GNCharacter.h:229`). | — | 🟢 Low. ⚠ **Stance is not communicated at all** — no camera-height blend, no HUD state. The player cannot see whether they are crouched, only that they are slower. `[PROPOSED]`: a `bCrouched` HUD tick, or a 0.2 s camera-height lerp. |

### 7.2 The rest — four built-ish, six not built at all

| System | Status | Spec | Dependencies | Risk |
|---|---|---|---|---|
| **Battery** | ❌ **NOT IN CODE** | `GDD.md:41`. **[PROPOSED]**: `float BatterySeconds` in `AGNCharacter`; drain only while `bFlashlightOn`; at ≤ 20 % the spot's `Intensity` gets a deterministic 3-frame dropout `[PROPOSED]` (deterministic, not random — a random flicker is unreadable and un-screenshottable, see §10); pickups are `BP_BatteryPickup` actors placed per level, `GDD.md:41`'s «батарейки собираются по уровню». | `BP_BatteryPickup` × N per level. **All audio is licence-blocked** — a pickup sound needs an asset and `AUDIO_SOURCES.md` has no licence-clear SFX (`CLAIMS_LEDGER.md` row 12 for voice, `CHASE_SPECS.md:252-261` for music). | 🟡 **Medium.** The mechanic is one float and one pickup class. 🟡 **The flicker is the design's only "economise" pressure and it currently does not exist**, so the flashlight has no cost and the dilemma is only half a dilemma. |
| **Hide (E)** | ❌ **NOT IN CODE** | `GDD.md:42`. `BP_HideVolume` at every bush / locker / under-table. Enters on overlap, `bCanJump = false` (§6.5), grants breath-hold (§5.3). | `BP_HideVolume`. **Is the `E` key even needed?** `[PROPOSED]` **no** — overlap-only. The GDD names E because it assumes a prompt; an automatic volume is fewer inputs and fewer ways to fail. Flag: `NOT IN GDD`-adjacent, this is a small deviation from `GDD.md:42`'s literal key. | 🟡 Medium. `GDD.md:27` names the park's hides («кусты, беседка, туалет, карусель»); `GDD.md:28` the factory's («под столами, в шкафах, за стеллажами»). ~15–20 volumes across two levels. |
| **Peephole** | ❌ **NOT IN CODE** — **and it must not be the flashlight** | `GDD.md:156`: «глазок (фонарик = смотреть в глазок, но **Дед видит свет**!)» — *peephole (flashlight = look through the peephole, but Grandpa sees the light!).* `LEVELS_TOWER_HOMEDAWN_SPEC.md:776` says the same and is right. **A peephole is a 1 cm stationary aperture; the flashlight is a 24 m handheld cone. They are different mechanics and reusing the cone makes the beat meaningless.** | `BP_Peeportal` per door. A fixed `SceneCapture2D` per peephole (or one, repositioned — `[PROPOSED]` one is cheaper and there is no reason to capture four at once). | 🔴 **The trap, named:** `GNThreat::OnPlayerFlashlight` (`GNThreat.cpp:178-189`) and the beam test (`:330-332`) both model a *handheld* cone. If peephole-light is fed to them, **Grandpa reacts to a light source that cannot move and cannot be aimed** — i.e. he dies to a stationary dot. **The peephole needs its own detection channel.** `[PROPOSED]`: a separate `bLightLeaking` bool on the `Peeportal`, set while the beam is on and the player is at it, which raises `Wander`'s bias toward the flat (§2.4) and can force `Stalk` at `LastKnownNoiseLocation = the flat's door`. **It never uses `FlashlightBeamDotThreshold` and never causes `Attack`.** |
| **Breath-hold (Space)** | ❌ **NOT IN CODE** | §5.3 in full. 5.0 s from a full pool, drain 1.2/s, only inside a `HideVolume` and only when he is ≤ 300 cm (`GDD.md:42`'s 3 m). | The `HideVolume` above, and the loudness wire (§3.4 step 2) for the 0.5 "he hears you breathing" stimulus. | 🟡 Medium. **Blocked on §3.4 step 2** — a stimulus that is never loudness-tested is a stimulus that cannot be loud. |
| **Vertical climb** | ❌ **NOT IN CODE** | `GDD.md:152`, `:167`. `MOVE_Custom` on `BP_LadderVolume`, per `LEVELS_TOWER_HOMEDAWN_SPEC.md` §2.3.2. **Grandpa climbs too** (`GDD.md:167`: «Дед лезет следом по лестнице») and `LEVELS_TOWER_HOMEDAWN_SPEC.md:775` is right that this must **not** go through Recast — his only movement primitive is `MoveToLocation` (`GNThreat.cpp:232/238/244/262`). | `BP_LadderVolume`; a navmesh-free pursuit path in `AGNThreat`; **§6's jump fix**; and `CHASE_SPECS.md:203-215` §4.2's unresolved ladder-stamina split. | 🔴 **High.** Four dependencies, one of which (`L_TowerNight`) does not exist. And `CHASE_SPECS.md:210` wants a **3.0 s ladder pool** against a 6.0 s sprint pool — a second spend on the same bar (§5.3 deliberately has one bar). **If a ladder drain is added it must be a third rate, not a second bar.** `[PROPOSED]` ladder = **1.0/s** (same as sprint: climbing is effort, not panic) so `LEVELS_TOWER_HOMEDAWN_SPEC.md`'s 3.0 s would need 3.0 of a 6.0 pool = half a sprint per ladder, **which is the better number and the one I would build.** |
| **Fall-death (> 1.5 m)** | ❌ **NOT IN CODE** | §6.6. 15 lines on top of the existing `TriggerDeath()`. | `bCanWalkOffLedges = true` (§6.3 option B) or a jump. | 🟢 **Low to build, high to ship** — the risk is entirely in the level design (every deck edge becomes lethal). Test every deck edge before the eye gate. |
| **Ear-to-door** | ❌ **NOT IN CODE** — **and it is nearly free** | `GDD.md:156`: «держи дверь: **подслушивание (ухо к двери)**» — *hold the door: eavesdropping (ear to the door).* `LEVELS_TOWER_HOMEDAWN_SPEC.md:777` calls it *"the cheapest feature in this list; probably BP-only."* **Reuse `AGNCharacter::SetListening` (`GNCharacter.h:107`) with a door-gated variant** — the listen mode already darkens the edges and forces the flashlight off, which is exactly right for a dark stairwell. | A `BP_ListenTrigger` at the door. The **audio** does not exist: `GDD.md:156` needs you to hear *him* on the other side of the door, and there is no licence-clear SFX of any kind in the project (`CLAIMS_LEDGER.md` row 12 for voice; `AUDIO_SOURCES.md` for the rest). | 🟡 **Low mechanically, 🔴 blocked on audio.** The mechanic is BP-only. The *content* is a licence blocker. **Do not build the mechanic speculatively** — an ear-to-door with silence behind it is worse than no mechanic. |

### 7.3 A rule for the whole section

`AGENTS.md` §5 forbids TODO stubs, dead code and untested paths. Two items above are currently in that category and must be resolved one way or the other before anything is merged:

- `GNThreat.h:33-35` — the `StimuliSource` subobject exists so Grandpa *"register[s] as a stimuli source for future sight"* and nothing ever registers. **Either give sight to something in Phase 4, or delete the subobject and the comment.** There is no third option that is not a TODO.
- `GNVoiceSubsystem.cpp:364-369` — `EnsureSubtitleWidget()` is **an empty function with a comment saying the widget is owned by the HUD Blueprint.** The comment is a reasonable design, but an empty `protected` method that nothing calls is a stub. **See §9.3 — this one has a real consequence, and it is that there is no subtitle widget in the project at all.**

---

## 8. Fail and win states

### 8.1 🔴 The death path is forked, and the AI takes the broken branch

**This is the most serious defect in the whole loop and it is not on any list.** I grepped all 8 source files for `TriggerDeath`:

```
GNCharacter.h:64     bool IsDead() const { return bDead; }
GNCharacter.h:111    void TriggerDeath();                    ← DECLARED
GNCharacter.cpp:356  void AGNCharacter::TriggerDeath()       ← DEFINED
                     ... and ZERO call sites anywhere.
GNThreat.cpp:136     GM->NotifyPlayerDied();                 ← the ONLY death path
```

**`GNThreat::SetState(Attack)` calls `GM->NotifyPlayerDied()` directly (`GNThreat.cpp:136`) and never calls `Player->TriggerDeath()`.** The two paths are:

| | **Player death path** — `TriggerDeath()` (`GNCharacter.cpp:356-379`) | **AI death path** — what actually runs (`GNThreat.cpp:130-138`) |
|---|---|---|
| `bDead = true` | ✅ `:362` | ❌ **never set** |
| `DisableInput(PC)` | ✅ `:364-367` | ❌ **never called** |
| `SetFlashlight(false)` | ✅ `:368` | ❌ **never called** |
| `GM->NotifyPlayerDied()` | ✅ `:374` | ✅ `:136` |
| `OnDeath()` (BP hook) | ✅ `:378` | ❌ **never called** |

**Consequences, all of which are visible in PIE the moment he catches you:**

1. **The player keeps walking after death.** `DisableInput` never runs. `GNCharacter::Tick:118` keeps emitting footstep noise at 120 cm intervals and `:135` keeps ticking stamina.
2. **The flashlight stays on.** `bFlashlightOn` stays `true`, and `TransitionCheck:320` keeps evaluating the beam against a "dead" player.
3. **`IsDead()` reads `false` forever**, so `TransitionCheck:309` (`if (!Player || Player->IsDead()) return;`) never short-circuits. **The guard that exists to stop the AI acting on a dead player does not fire.**
4. **`OnDeath()` never fires** — so `GDD.md:45`'s death presentation (jumpscare, white noise, red screen, silence, «дождь продолжается») has **no hook to hang on** unless the Blueprint implements it on `OnStateChanged(Attack)` instead, which is not what the function is for.

**`[PROPOSED]` fix — one line, in the right place.** `GNThreat.cpp:134-137`:
```cpp
	case EGNThreatState::Attack:
		GetCharacterMovement()->StopMovementImmediately();
		OnAttackLunge();
		if (GM)
		{
			// Route the kill through the player's own death path. Calling
			// GM->NotifyPlayerDied() from here skips bDead, DisableInput,
			// SetFlashlight(false) and OnDeath() — so the player walks away
			// from his own death with the torch still on.
			if (AGNCharacter* P = GM->GetPlayerCharacter())
			{
				P->TriggerDeath();   // which itself calls GM->NotifyPlayerDied()
			}
			else
			{
				GM->NotifyPlayerDied();
			}
		}
		break;
```
`TriggerDeath()` is already idempotent (`:358-361` returns on `bDead`) and already calls `NotifyPlayerDied()` (`:374`), so the GameMode path is unchanged and the `bNotifiedDeath` guard (`.cpp:101-105`) still holds. **~8 lines, no new state, no new class, and it makes `GNCharacter::TriggerDeath` — currently dead code — the single death entry point, which is what `AGENTS.md` §5 demands.**

⚠ **Until this lands, do not sign off any death-beat visual.** `GDD.md:45` is the single most important line in the GDD and the code cannot currently deliver it.

### 8.2 Fail states, per level

| Level | Fail trigger | What the player sees | Code path | State |
|---|---|---|---|---|
| **1 Park** | `Dist ≤ 220` in the dark (`:368`), or beam inside 9 m + `|Δz| ≤ 900` (`:341-349`) | `GDD.md:45` verbatim: *jumpscare — Grandpa's face from antag.png filling the screen, white noise, red screen* — and then **not** the joke line: «ИГНАТ, Я СКОВОРОДУ ЗАБЫЛ» — *нет*. **Просто тишина и «дождь продолжается» на чёрном.** — *just silence and "the rain continues" on black.* | `SetState(Attack)` → §8.1 | 🔴 path broken (§8.1); 🟡 the face asset is `antag_face_4k.uasset` (12.4 MB) — ✅ **exists** |
| **2 Factory** | same | same | same | 🔴 same |
| **3 Tower** | same, **or** any drop > 1.5 m (§6.6) | same — **a fall should be silent, not a jumpscare** `[PROPOSED]`: `GDD.md:167`'s «падение = смерть» is a different death, and reusing the face would be wrong | §6.6 | ❌ fall-death not in code |
| **4 Home** | `GDD.md:156`: «**Дед входит через подъезд**» — *Grandpa gets in through the entrance* | `[PROPOSED]` **not a jumpscare** — a quiet failure: he is simply already in the flat, and the game ends. The horror of the finale is that the safe room failed. | — | ❌ `L_HomeDawn` does not exist |

**One design rule for all four, from `GDD.md:45`:** **the death presentation is identical in Phases 1–3 and the joke line is never said.** The GDD explicitly rejects the joke; do not let anyone "improve" it by adding the line. `BEAT_SHEET.md:74` states the same and is right that the rejection is part of the design.

### 8.3 Win states, per level

| Level | Win condition | Authority | Mechanism | State |
|---|---|---|---|---|
| **1 Park** | **Reach the entrance door.** «любое время» — *any time*, i.e. **no clock** | ✅ `GDD.md:43`, verbatim | `bClockAwardsWin = false` + `BP_Trigger_EntranceDoor` → `AwardNightSurvived()` (§2.3) | ❌ trigger is `NOT IN GDD` and must be authored |
| **2 Factory** | **6:00 on the drying-shop floor.** 8 real minutes | ✅ `GDD.md:43`, verbatim | `bClockAwardsWin = true` + `RealSecondsPerGameHour = 80.0` (§2.2) | 🟡 one Blueprint property |
| **3 Tower** | **Through the drying-shop window.** «Цель: пролезть в окно сушильного цеха» | ✅ `GDD.md:152` | `bClockAwardsWin = false` + `BP_Trigger_DryingShopWindow` | ❌ level does not exist |
| **4 Home** | **Hold the door until 6:00**, then watch from the window | ✅ `GDD.md:156` | `bClockAwardsWin = true` + `RealSecondsPerGameHour = 80.0` | ❌ level does not exist |
| **Game** | — | — | — | ⚠ `BEAT_SHEET.md:264` §9 item 9 flags that `GDD.md:47`'s «6:00 в сушильном цехе» and `GDD.md:152`'s Tower are **not reconcilable as written** — the shop is Phase 2's win and Phase 3's goal. `BEAT_SHEET.md` adopts *Reading A* (the 6:00 moves to Phase 4). **I adopt it too**: the table above is Reading A, and it is the only reading in which all four levels have a win. `[PROPOSED]` interpretation, not a GDD statement. |

**What `FinishNight(true)` does, and what it does not do:** `GrandpaNightGameMode.cpp:113-130` sets `bNightOver = true` (`:115`, and `Tick:61-64` early-returns on it), disables the threat (`:117-120` — hidden, no collision, no tick, perception deactivated, path following paused), then fires `OnNightSurvived()` (`:124`). **`OnNightSurvived` is a `BlueprintImplementableEvent` with no implementation anywhere** — the load transition, the dawn ramp and the credits are all level/Blueprint content that does not exist. 🟡 This is fine as an architecture and wrong as a status: **"the win event fires" is not the same as "the player sees a win screen."**

---

## 9. The HUD

### 9.1 The table — what is on screen and when

| # | Element | When it appears | Source of truth | Bindable today? | State |
|---|---|---|---|---|---|
| 1 | **Night clock** — `00:00 … 06:00`, small, top-centre | Whole night, all 4 levels | `GetCurrentGameHour()` `GrandpaNightGameMode.h:36-37`; `GetNightProgress()` `:40-41`; `OnGameHourPassed(int32)` `:65-66` | ✅ all three are `BlueprintPure`/`BlueprintImplementableEvent` | ❌ **no widget.** ⚠ `BEAT_SHEET.md:153` records that `OnGameHourPassed` **has never been observed firing in PIE** — the dawn track and any per-hour stinger inherit that. **Verify before designing against it.** |
| 2 | **Stamina / air bar** — 320×8, bottom-centre | **Only** while `bChaseActive` **or** inside a `HideVolume` (§5.4) | `GetStaminaNormalized()` `GNCharacter.h:87-88`; `OnStaminaChanged(float)` `:128-129` | ✅ both exist, 20-step quantised | ❌ **no widget.** GDD §7 item 6 («UI: часы ночи, шкала дыхания, батарея фонаря») lists it as a todo |
| 3 | **Flashlight battery** | While `bFlashlightOn` **or** below 100 % | — | ❌ **no source exists** (§7.2) | ❌ two absences: no battery variable, no widget |
| 4 | **Listen vignette** — screen darkens at the edges | While `bListening` | `IsListening()` `GNCharacter.h:60-61`; `OnListeningChanged(bool)` `:117-118` | ✅ both exist | ❌ **no widget.** ⚠ **This is the loop's first verb and it is currently invisible** — see §7.1 |
| 5 | **Subtitles** | While a voice line plays | `UGNVoiceSubsystem::GetActiveSubtitle()` `GNVoiceSubsystem.h:110-111`; `GetSubtitleFade()` `:114-115`; `IsPlaying()` `:106-107`; `OnLineFinished` `:118-119` | ✅ **the data layer is complete** | 🔴 **no widget class exists at all** — §9.3 |
| 6 | **Crouch indicator** | Persistent while crouched | `IsCrouched()` (ACharacter, built-in) | ✅ | ❌ no widget. 🟡 **Lowest priority** — the camera can carry it instead (§7.1) |
| 7 | **Objective marker** | Always, once past the intro | — | ❌ no source | ❌ `NOT IN GDD`. 🟡 **Recommended anyway**: `GDD.md:27` is a *crossing* ("пересечь ночной парк от остановки до дома") and a park with a hand-built geography plus a 40 m blind elder is unfair without one. `[PROPOSED]` |
| 8 | **Proximity / threat tier** | Never — **by design** | `EGNProximity` `GNGameTypes.h:29-35`; `CloseProximityDistance` `GrandpaNightGameMode.h:88-89`; `NearProximityDistance` `:91-92` | 🟡 the enum and the distances exist; **nothing consumes them** | ⛔ **DO NOT BUILD.** See below |
| 9 | **Jumpscare / death card** | On death | `GDD.md:45` | — | ❌ blocked by §8.1 |
| 10 | **Pause / settings** | Pause | `GNGameUserSettings` (27 KB, 2026-09-25 22:55) | 🟡 the C++ class is substantial; **zero UMG assets in `Content/`** (`BEAT_SHEET.md:233`) | ❌ no menu. ⚠ `GDD.md:98` flags that `GNGameUserSettings` defaults `AAMode = DLSSQuality`, which silently gives TSR — **change the default to `TSR` before any menu ships** (`AGENTS.md` §2.5 says the same) |

### 9.2 On element 8 — the one thing the HUD must never have

`EGNProximity` (`GNGameTypes.h:29-35`) has exactly three values, `Far` / `Near` / `Close`, and `GrandpaNightGameMode.h:87-92` gives them distances (1200 / 3600 cm). **This is a "how close is he" readout, and building it would delete the game.**

GDD §2.1 (`GDD.md:39`) gives the player a **listening** mode whose entire purpose is that **the world narrows and his steps become louder and directional**. A HUD that reports his distance converts a *listening* problem into a *reading* problem, and the listening problem is the game. `GDD.md:24` — he hunts by sound, he does not need a health bar.

`LEVELS_TOWER_HOMEDAWN_SPEC.md:380` reaches the same conclusion from the other side: *"Do not reuse `EGNProximity` for it [the vertical metal-rattle layer] — the enum has exactly 3 values and is the wrong shape."* **Both documents independently land on "do not surface this." Adopted as a hard rule.**

**What replaces it:** the audio mix. `EGNProximity` is the right shape for an **audio** tier, not a visual one. `LEVELS_TOWER_HOMEDAWN_SPEC.md:375-380` is right that the Tower's vertical signal must be a per-surface footstep plus a `MetalRattle` layer driven by **vertical distance**, not by `EGNProximity` at all.

### 9.3 The subtitle widget — the precise, provable state

**`UGNSubtitleWidget` does not exist as a class anywhere in the project.** I grepped all 8 source files for the identifier. The complete result:

```
GNVoiceSubsystem.h:14     class UGNSubtitleWidget;      ← forward declaration, and nothing else
```

**That is the only occurrence.** It is a bare forward declaration with no `UCLASS`, no `.h`, no `.cpp`, no `.generated.h`.

And the function that would use it, `GNVoiceSubsystem.cpp:364-369`, verbatim in full:
```cpp
void UGNVoiceSubsystem::EnsureSubtitleWidget()
{
	// Widget is created/owned by the HUD Blueprint — this function exists so
	// Blueprint subclasses can bind; C++ keeps the subsystem decoupled from UMG
	// so it can be used in levels without any HUD.
}
```

**Verdict, stated precisely — and the comment is half-right, which is why this has survived:** the *architecture* is defensible (a world subsystem that does not depend on UMG is good practice, and the decoupling rationale in that comment is correct). **But the *implementation* is a stub in shipped code**, and it has a consequence the comment does not acknowledge: **the comment says "created/owned by the HUD Blueprint", and there is no HUD Blueprint.** `BEAT_SHEET.md:233` — *"any UMG widget (HUD, subtitles, menus)"* is in the absent list. So the widget is owned by nothing.

**What this means for the loop:** GDD §11 (`GDD.md:158-162`) specifies **three cutscenes built on TTS voice + subtitles** (`CS_INTRO`, `CS_MIDPOINT`, `CS_FINALE`), and `CUTSCENE_SPECS.md` (60 KB) specs all three. **Every one of them depends on a subtitle widget that does not exist.** The *data* side is done — `GetActiveSubtitle()` returns language-switched `FText` (`GNVoiceSubsystem.cpp:339-347`) and `GetSubtitleFade()` is a 0.25 s-in / 0.5 s-out envelope (`:349-362`). **The presentation side is zero.**

**Two ways to close it, and the choice matters for the licence ledger:**

| | Approach | Note |
|---|---|---|
| ✅ **a** | **`WBP_Subtitle` in UMG**, bound to `GetActiveSubtitle()` + `GetSubtitleFade()`. Then `EnsureSubtitleWidget()` should be **deleted**, not filled — the HUD owns the widget, which is what the comment already claims. | **This is the correct fix and it is the cheapest.** Deleting a stub satisfies `AGENTS.md` §5 outright; filling it in with `CreateWidget` would re-couple the subsystem to UMG and make the comment's own argument false. |
| b | Implement `EnsureSubtitleWidget()` with `CreateWidget<UGNSubtitleWidget>` and a real `UGNSubtitleWidget` class | ⛔ Worse. It re-couples, **and** it means new C++ in a lane I do not own. |

⚠ **Licence constraint on the subtitle widget, from `CLAIMS_LEDGER.md` row 12** (§0.2). Building it is correct engineering. **Shipping it in a commercial build is not currently possible**, because every line it would display is CPML non-commercial *at the output level*. **Spec now, ship after the voice is replaced.** Do not let the licence block stop the widget being built — it is a 20-line UMG asset and the *data* side is already done.

⚠ **One more, from `AGENTS.md` §2.3's own hard-won lesson:** §2.3 records that a first look at a render showed garbage and the cause was an **unframed viewport**. The same trap exists for HUD verification: **a screenshot of the editor viewport contains no HUD at all** (the HUD only exists in PIE). §10.5's HUD rows therefore require `shots_pie_*.json`-style PIE capture, and `shots_nopie.json` in `_staging` (written 23:12:41, 138 B) is the record of a lane already having been caught by this.

---

## 10. Testability

### 10.0 The measurement rules — read before any row

| Rule | Value | Evidence |
|---|---|---|
| **Static-scene noise floor** | **9.8835 %** at tolerance 12, 753×856, 1.0 s apart | **measured by me this session**, §0.3 |
| **Pass threshold for "the image changed"** | **> 10.0 %** | a delta at or below the floor is indistinguishable from TSR jitter |
| **A delta below 10 % proves nothing.** | — | `rt_on_A` vs `rt_on_B` is the *same frame* and scores 9.88 % |
| **Differ self-test, mandatory** | same file twice → **must be 0**; two known-different files → **must be > 10** | a broken differ returns 0 for everything (`_staging/imgdiff.ps1:3-5`) |
| **The validated differ** | `E:\GNight\_staging\imgdiff.ps1` | 69 lines, `Marshal.Copy` at `:27-28` |
| **Capture shape** | `CaptureViewport` **requires** both `captureTransform` **and** `annotations`; zero the annotations for a clean frame; parse `content[0].text` as JSON → `returnValue.image.data` | `rt_evidence.md:94`, `:185-188` |
| **Console exec** | **❌ not exposed via MCP.** Verified across all toolsets. | `rt_evidence.md:208`, `:175` |
| **Synthetic input** | **❌ does not exist in any MCP toolset.** | `rt_evidence.md:9`, `:208` |

**The consequence, stated once, because it governs half this section: there is no agent-drivable way to press a key.** Every mechanic in §3, §4, §5 and §6 that requires the player to *move*, *crouch*, *flashlight*, *sprint* or *hold breath* **cannot be verified by an agent today.** The verification methods below therefore come in two classes, and the class is stated on every row:

- **[P]** — **PIE + a human at the keyboard.** The only honest option today.
- **[H]** — **needs one new `UFUNCTION(Exec)` debug surface first** (§10.6). Once that lands, most rows move to **[H]** and become agent-drivable, which is the single highest-leverage change in this document.

### 10.1 Perception and stealth

| # | Mechanic | Verification method | Class | Pass criterion |
|---|---|---|---|---|
| 1 | **Hearing radius (walk)** | Place the player at a known distance with the camera fixed; read `HearingConfig->HearingRange` and confirm the value; then **walk** and record the distance at which `GetThreatState()` flips `Wander → Stalk`. Do it at 3 distances. | **[P]** | post-§3.4 step 3: `Stalk` at **40 m ± 3 m** (`GDD.md:40`). Pre-step-3: **22 m**. **The 22 → 40 delta is the proof the change landed.** |
| 2 | **Hearing radius (sprint)** | same, holding Shift with a chase open | **[P]** | **120 m ± 6 m** post-step-3; 66 m pre. `GDD.md:40` |
| 3 | **Crouch is quieter** | Fixed distance, crouch vs. walk, count frames in `Wander` before `Stalk` | **[P]** | crouch delays `Stalk` by **> 2×** the walk's time. ✅ **Assert the 2.222× ordering, which §3.2 shows holds at _every_ normalisation** (per event, per step, per metre — because the interval is distance-based). ⚠ **Do not assert a per-second figure**; 4.85×/s is a cadence artefact, not loudness |
| 4 | **Loudness wire landed** | read the `LastNoiseLoudness` assignment at `GNThreat.cpp:164` in the compiled binary's source | **[H]** | the literal `= 1.0f` is gone; `Stimulus.Strength` is used. **A source read is sufficient and is the cheapest test in this table** |
| 5 | **Thresholds are live** | emit a synthetic noise with a debug setter and read the resulting state | **[H]** | needs `gn_DebugReportNoise(Loudness)` (§10.6). Post-wire: `L = 0.2` → **no** transition; `L = 0.5` → `Stalk`; `L = 1.7` → `Charge` |
| 6 | **Beam at range = Retreat** | aim at him from 15 m, hold F, time the transition | **[P]** | `Retreat` at **1.2 s ± 0.2 s** (`GNThreat.h:87`) |
| 7 | **Beam in face = death** | aim from 8 m | **[P]** | `Attack` on the **same frame** the beam lands. No exposure grace |
| 8 | **Beam cliff at 24 m** | aim at 23 m then 25 m | **[P]** | 23 m accumulates exposure; 25 m does not. ⚠ `FlashlightRange` = 2400 (`GNCharacter.h:142`). **This is a known roughness, not a pass/fail** — §3.3 |
| 9 | **3D cone (BUG-T1)** | stand one deck above him, torch on, **looking sideways** | **[P]** | **no** `Attack`. Pre-fix this was a guaranteed death. **This is the regression test for the fix** |
| 10 | **Vertical bound (BUG-T1)** | stand 1 deck above, torch aimed **down** | **[P]** | with `FlashlightVerticalLethalRange` at the 900 default → `Attack` (bit-identical to old). With it set **below the 420 cm deck pitch** → `Retreat` instead. **Both are correct at different settings; the level must set the second** |
| 11 | **Retreat ladder (BUG-T2)** | beam him on a 5 m deck | **[P]** | he moves *or* holds still. **He must not freeze for 8 s in the player's face.** Time to first movement < 2 s |
| 12 | **Stalk acceptance (BUG-T3)** | walk 4.4 m from a noise on a 5 m deck | **[P]** | with the 440 default he arrives and stops; with `StalkAcceptanceRadius = 120` he creeps in. **Park/Factory must be bit-identical at 440** (`GNThreat.h:50-52`) |
| 13 | **World-origin safe spot** | stand on the gazebo at (0,0,0), force a `Stalk` | **[P]** | ⚠ **currently FAILS** — `GNThreat.cpp:394` refuses to `Charge` a zero-vector location. **This row is a bug report until the `bHasNoiseLocation` fix (§3.2) lands** |
| 14 | **The flashlight click** | toggle F from 80 m away while he is in `Wander` | **[P]** | he goes to `Stalk` at your **exact** position, from any distance. ⚠ **Currently unbounded** (§3.2). Pass criterion after the `[PROPOSED]` gate: `Stalk` only within 20 m |

### 10.2 The state machine

| # | Mechanic | Verification method | Class | Pass criterion |
|---|---|---|---|---|
| 15 | **Full 5-state cycle** | record `GetThreatState()` every 0.25 s for 120 s into a log; plot | **[P]** | all five states observed. `Wander → Stalk → Charge` is reachable **without** the flashlight; `Attack` is reachable from `Stalk` and `Charge` |
| 16 | **State durations** | same log | **[P]** | `Stalk` cold-out **14 s** (`:387`), `Charge` give-up **12 s** (`:402`), `Retreat` **8 s** (`:410`), `Wander` drift **16 s** (`:379`). Each **± 0.5 s** |
| 17 | **Speeds** | read `GetCharacterMovement()->MaxWalkSpeed` on each transition | **[P]** | 170 / 260 / 520 / 0 / 260 cm/s (`GNThreat.h:105,109,113,132,141`) |
| 18 | **No death while retreating** | beam him at 10 m, then close to 2 m while he flees | **[P]** | 🔴 **currently FAILS** — `:368` has no state guard (§4.2b). **This is the regression test for that fix** |
| 19 | **`Wander` convergence** | stand still in the far corner of `L_ParkNight` and log his distance over 180 s | **[P]** | ⚠ **currently FAILS** — he never leaves an 18 m patch 60 m away (§2.4). Pass: he reaches you **within 180 s** after the `ObjectiveMarker` bias lands |
| 20 | **`MoveToLocation` latch** | read the path-following component's request count per second in `Stalk` | **[H]** | 🔴 **currently ~60/s** (§4.2a). Pass: **1 request per (arrival ∨ new noise ∨ 3 s timeout)** |
| 21 | **`Stalk` actually stops and listens** | watch him in `Stalk` for 5 s | **[P]** | he arrives at `StalkAcceptanceRadius` and **stops**, rather than jittering on the boundary. **Fails today** |
| 22 | **`IsAlreadyBound` guard** | start PIE, hot-recompile a Blueprint mid-session, restart PIE 3× | **[P]** | ⚠ `AGENTS.md` §4 priority 1 item 1: **compiled 25.09, never run in PIE.** Zero `Ensure` in the log. This is the guard for the 15.09 `ScriptDelegates.h:1551` crash. **Highest-value unverified item in the project** |

### 10.3 Stamina, breath, movement

| # | Mechanic | Verification method | Class | Pass criterion |
|---|---|---|---|---|
| 23 | **Sprint gate** | hold Shift with no chase open; then open one and hold again | **[P]** | no chase → `IsChaseSprintActive()` **false**, speed 240. Chase → **true**, 400. **Never** true while `IsListening()` or `IsCrouched()` (`:137-142`) |
| 24 | **Stamina arithmetic** | log `GetStaminaNormalized()` at 10 Hz for 30 s while alternating sprint/walk | **[P]** | 1.0 → 0.0 in **6.0 s ± 0.2**; 0.0 → 1.0 in **12.0 s ± 0.4**; linear, rate 0.5/s |
| 25 | **20-step quantisation** | count `OnStaminaChanged` invocations over a full drain | **[P]** | **≤ 21** invocations per drain, not 360. `:162-167` |
| 26 | **20 s chase distance** | place the player, open the chase, run the pattern from `CHASE_SPECS.md:130-135` | **[P]** | **60.8 m ± 4 m**, with sprint at 8.0 s and walk at 12.0 s. ⚠ **This is the number `CHASE_SPECS.md:126-139` published. It must not drift** |
| 27 | **Breath-hold 5.0 s** | enter a `HideVolume` with him at 2.9 m, hold Space | **[H]** | the bar empties in **5.0 s ± 0.3** (§5.3: 6.0 pool ÷ 1.2 drain) |
| 28 | **Breath-hold is scoped** | hold Space outside a `HideVolume`; then inside one with him at 3.1 m | **[H]** | **no drain in both cases** — the drain needs hide-volume **and** ≤ 300 cm |
| 29 | **Forced exhale** | let the meter empty in cover | **[H]** | 2.0 s at loudness 1.0. ⚠ **not yet in code** |
| 30 | **Bar is hidden outside chases** | screenshot in the base loop and inside a chase | **[P]** | absent / present. ⚠ **screenshots in the editor viewport contain no HUD** — these need PIE capture (§9.3) |
| 31 | **Jump range** | jump a measured gap at walk and at sprint | **[P]** | post-§6.4: walk-jump **2.20 m ± 0.15**, sprint-jump **3.67 m ± 0.25**. ⚠ **both currently 0** |
| 32 | **Air control** | start a jump, change direction mid-air | **[P]** | the arc changes measurably. `AirControl = 0.30` — pass if the landing point moves > 0.3 m |
| 33 | **Ledge fall** | walk off a 2 m ledge | **[P]** | `IsDead()` **true**. 🔴 **requires §8.1 first** — today the fall path cannot even mark the player dead |
| 34 | **Fall under 1.5 m** | step down a 1 m ledge | **[P]** | survive. **No fall-damage curve exists** — the threshold is binary |
| 35 | **No jump while hiding** | press Space inside a `HideVolume` | **[H]** | no jump; breath-hold engages instead (§6.5 option iii) |
| 36 | **Navmesh step height vs. player** | build a 60 cm stair and a 1.0 m ledge; try both | **[P]** | the player can walk both. ⚠ **the navmesh agent (35 cm) can do neither** — Grandpa visibly fails to follow. **Reconcile per §6.4** |

### 10.4 Night structure, fail and win

| # | Mechanic | Verification method | Class | Pass criterion |
|---|---|---|---|---|
| 37 | **`bClockAwardsWin` (the standing-still fix)** | start `L_ParkNight`, stand still, watch `IsNightOver()` for 400 s | **[P]** | 🔴 **currently FAILS — `FinishNight(true)` at 360 s** (`:70-73`). **Pass: never.** Then walk to the door and confirm `OnNightSurvived()` fires |
| 38 | **Per-level clock** | read `RealSecondsPerGameHour` from each GameMode BP; run the clock | **[P]** | Park 60, **Factory 80**, Tower 45, Home 80. `GetCurrentGameHour()` hits 6.0 at **480 s in the Factory** |
| 39 | **`OnGameHourPassed` fires** | log the six hour callbacks | **[P]** | 1..5 each fire once. ⚠ **`BEAT_SHEET.md:153`: never observed in PIE.** The dawn track and any hour stinger are blocked on this row |
| 40 | **Death path is unified** | kill the player and immediately read `IsDead()`, `IsFlashlightOn()`, and whether input still responds | **[P]** | 🔴 **currently FAILS on all three** (§8.1). Pass: `IsDead()` true, torch off, input disabled, `OnDeath()` fired **exactly once** |
| 41 | **No post-death noise** | after death, move the pawn and watch for `ReportNoiseEvent` | **[P]** | zero events. Fails today (`:118` still runs because `bDead` is false) |
| 42 | **The joke line is absent** | read the death card | **[P]** | «ИГНАТ, Я СКОВОРОДУ ЗАБЫЛ» **must not appear** (`GDD.md:45` rejects it) |
| 43 | **Fall death ≠ jumpscare** | fall on the Tower | **[P]** | silent death, no face. `[PROPOSED]` (§8.2) |

### 10.5 HUD

| # | Mechanic | Verification method | Class | Pass criterion |
|---|---|---|---|---|
| 44 | **Clock renders** | PIE capture at 0 h and at 5 h | **[P]** | `00:00` then `05:00`. **PIE capture only** — the editor viewport has no HUD (§9.3) |
| 45 | **Listen vignette** | PIE capture, Ctrl down vs. up | **[P]** | edge darkening present / absent. 🔴 **currently identical frames** — this is the loop's first verb rendering as nothing |
| 46 | **Stamina bar visibility** | PIE capture: base loop / chase / hide volume | **[P]** | absent / present / present, per §5.4 |
| 47 | **Subtitles** | play a line via `PlayVoiceLine()`; PIE capture | **[P]** | text + 0.25 s fade-in. 🔴 **no widget class exists** (§9.3) — the data layer passes, the render cannot |
| 48 | **No proximity readout** | PIE capture with him at 5 m | **[P]** | **nothing appears** (§9.2). **This is a pass, not a fail** — a regression here means someone built the thing they were told not to |

### 10.6 🔴 The one addition that unlocks half this table

`rt_evidence.md:208` — *"No console-exec tool exists anywhere in the available toolsets"* — and `rt_evidence.md:9` — *"no synthetic-input tool exists."* Every **[P]** row above needs a human at a keyboard, which is the bottleneck on the entire project.

`[PROPOSED]` — a **small `Exec` surface on the GameMode**, ~40 lines, no new class, no asset:

```cpp
	// --- Agent/debug drive surface (Exec: reachable from the console ` key) ---
	UFUNCTION(Exec) void gn_SetNightHour(float H);      // jump the clock, incl. H=99 to win
	UFUNCTION(Exec) void gn_SetPlayerAt(float X, float Y, float Z);   // position for distance tests
	UFUNCTION(Exec) void gn_SetThreatAt(float X, float Y, float Z);
	UFUNCTION(Exec) void gn_ForceState(int32 State);    // drive the 5-state machine directly
	UFUNCTION(Exec) void gn_ReportNoise(float Loudness);// drive the loudness axis in §3
	UFUNCTION(Exec) void gn_SetStamina(float S);
	UFUNCTION(Exec) void gn_DumpState();                // one line: all of the above + timers
```

**What it buys, concretely:** rows 4, 5, 15, 16, 20, 27, 28, 29, 35 move from **[P]** to **[H]** — nine rows, including every one of the §3 loudness and §5 breath rows, which are otherwise untestable by an agent at all.

⚠ **The honest limit, and it is real:** `UFUNCTION(Exec)` is reachable from the **console** (`~` in PIE / the editor), and **console exec is not exposed via MCP** (`rt_evidence.md:208`). So this does **not** make the loop agent-drivable end to end — a human still presses `~`. **It makes the *state* drivable and *observable*, which is the half that matters:** an agent can now place the player at exactly 40 m, fire one synthetic noise at a chosen loudness, and read the resulting state, with no key-press timing and no human judgement in the loop. **That converts "we think the AI does X" into "the AI did X, here is the log."**

⚠ **Ship it behind `#if !UE_BUILD_SHIPPING`.** `AGENTS.md` §5 forbids shipping untested and dead paths; a debug surface in a Shipping build is exactly that.

⚠ **This is a `Source/` change and I do not own that lane.** Specified, not written. It is ~40 lines and it is the cheapest unblock available.

---

## 11. Known-blocked

| # | Blocked item | Blocked on | Who |
|---|---|---|---|
| 1 | **Everything requiring movement, in PIE, by an agent** | No synthetic-input tool in any MCP toolset (`rt_evidence.md:9,208`) and no console exec | Needs an `Exec` surface (§10.6) **and** a human at `~` |
| 2 | **`L_TowerNight`** — does not exist as a `.umap` | A multi-session level build (`LEVELS_TOWER_HOMEDAWN_SPEC.md` §5) | Level lane |
| 3 | **`L_HomeDawn`** — does not exist | Same | Level lane |
| 4 | **Every jump gap, in any level** | `JumpZVelocity = 0` + `AirControl = 0` (`GNCharacter.cpp:50-51`) | §6.4 |
| 5 | **The fall-death (1.5 m)** | the jump fix, **and** §8.1 — the death path cannot mark the player dead | §6.6 + §8.1 |
| 6 | **Crouch as a mechanic** | the loudness wire (§3.4 step 2) — today crouch changes nothing the AI can see | §3.4 |
| 7 | **Sprint as a risk gradient** | the loudness wire + `HearingRange = 7273` | §3.4 steps 2–3 |
| 8 | **The GDD's rain mechanic** (`GDD.md:40`: «порог слышимости падает») | a live threshold to drop — **it does not exist** | §3.4 step 2 |
| 9 | **The death presentation** (`GDD.md:45`) | §8.1 — there is no hook and no working death path | §8.1 |
| 10 | **The peephole** (`GDD.md:156`) | a detection channel that is not the flashlight cone (§7.2) | — |
| 11 | **Ear-to-door** (`GDD.md:156`) | **audio** — no licence-clear SFX exists in the project at all | `AUDIO_SOURCES.md`; `CLAIMS_LEDGER.md` row 12 |
| 12 | **Heartbeat music** (`GDD.md:166`) | **no MetaSound graph exists**, and a sample would hit the licence wall. `CHASE_SPECS.md:252-261` | Audio lane |
| 13 | **All three cutscenes** (`GDD.md:158-162`) | `CUTSCENE_SPECS.md` (60 KB) specs them; **zero Level Sequences exist**; and the subtitle widget does not (§9.3) | — |
| 14 | **Both chases** | `CHASE_1` needs a lockable door, a 60 m covered path, a chase-trigger volume, a stamina HUD, and an SFX set (`CHASE_SPECS.md:309-323`). `CHASE_2` needs the Tower | `CHASE_SPECS.md` §6.2, §7.3 |
| 15 | **The 40 m / 120 m hearing figures** | step 3 of §3.4 is a **deliberate change to `L_ParkNight`** and must be PIE-measured, not argued | §10.1 rows 1–2 |
| 16 | **Battery / "economise"** | not in code; needs a pickup class and a licence-clear sound | §7.2 |
| 17 | **The `IsAlreadyBound` guard, verified** | `AGENTS.md` §4: compiled 25.09, **never run in PIE** | §10.2 row 22 |
| 18 | **The dawn track** | `OnGameHourPassed` has never been observed firing (`BEAT_SHEET.md:153`) | §10.4 row 39 |
| 19 | **All 25 footstep groups** | `GDD.md:124` — «Отсутствуют полностью» — absent entirely, and no licence-clear SFX source | Audio lane |
| 20 | **Anything commercial** | `CLAIMS_LEDGER.md` row 12: all 44 XTTS-v2 lines are CPML **at the output level** — `Use for revenue-generating activity … is not a non-commercial purpose`. The HUD, the subtitles and the cutscenes are all unshippable until the voice is replaced | **LO decision** |

---

## 12. UNVERIFIED

**Everything in this list is a claim I could not prove from the files I read. None of it is asserted anywhere above as fact.**

| # | Claim / open item | Why it is unverified | Who resolves it |
|---|---|---|---|
| 1 | **`GravityZ` is UE's default −980** | **I did not read any `Config/*.ini` this session** (out of lane). Every number in §6.4 scales inversely with it. **Verify before tuning the jump** | Read `Config/DefaultEngine.ini` |
| 2 | **UE hearing is `sensed iff loudness × HearingRange ≥ distance`** | This is the documented model, but I did not read `UAISenseConfig_Hearing` in the 5.8.3 source. **The whole of §3.4's arithmetic rests on it.** §10.1 rows 1–2 measure it empirically, which is the right way | PIE measurement |
| 3 | **`Stimulus.Strength` carries the reported loudness** | Same. Not read in engine source | PIE measurement |
| 4 | **`OnGameHourPassed` fires** | Never observed in PIE (`BEAT_SHEET.md:153`) | §10.4 row 39 |
| 5 | **Animations play in PIE** — `GN_Grandpa_Anim_GN_Endo_GN_{Idle,Walk,Charge,Grab}` | `AGENTS.md` §4 priority 1 item 1: the assets exist, reproduction is **not documented** | PIE |
| 6 | **`Perception` binding, verified** | `GNThreat.cpp:54-57` is compiled; never exercised in PIE | §10.2 row 22 |
| 7 | **World origin is safe because of `IsZero()`** | Provable by reading `GNThreat.cpp:394`, **but I have not stood on the gazebo in PIE.** `L_ParkNight`'s gazebo-at-origin is from the orchestrator's brief, and `rt_evidence.md:156` calls the origin a *template-leftover* sector — the two may not even describe the same place | PIE |
| 8 | **The world's real park geography** | `rt_evidence.md:156` says the world-origin sector is template leftovers; the brief says a hand-built park with a gazebo at origin. **They may be describing different things.** I am not relying on either | Level lane |
| 9 | **Flashlight battery, and the whole "economise" pressure** | `GDD.md:41` states it; nothing in `Source/` implements any part of it. I verified the absence by reading all 8 files | — |
| 10 | **Whether 1.2× breath drain is the right coupling** | §5.3's *arithmetic* is derived and exact. The *taste* judgement (that 1.2 makes breath a memorable unit) is mine, and `GDD.md:168` supports the coupling without specifying a rate | **LO** |
| 11 | **Whether the fear curve in §2.1 is right** | The whole `Tension 1-10` column is `[PROPOSED]`. The *phases* are cited; the *shape* is my judgement | **LO** |
| 12 | **Phase durations for 3 and 4** | `NOT IN GDD`. Adopted from `LEVELS_TOWER_HOMEDAWN_SPEC.md` §2.7.1 / §3.7.1. `BEAT_SHEET.md:257-258` and `CHASE_SPECS.md:406` agree they are absent | **LO** |
| 13 | **Phase 1's win trigger** | `NOT IN GDD` (`BEAT_SHEET.md:262`). §2.3 proposes a door volume | **LO** |
| 14 | **The 6:00 win vs. the Tower** (`GDD.md:47` vs `GDD.md:152`) | Unreconcilable as written (`BEAT_SHEET.md:264`). I adopt Reading A, as `BEAT_SHEET.md` does. **`[PROPOSED]` interpretation, not a GDD statement** | **LO** |
| 15 | **Whether hiding needs the `E` key** | `GDD.md:42` names E; §7.2 proposes overlap-only. A small deviation from the GDD's literal text | **LO** |
| 16 | **Rain masking / puddle ringing** | `GDD.md:40` names it; nothing implements it; the numbers in §3.5 are `[PROPOSED]` | §3.4 step 2 first |
| 17 | **`Stalk` acceptance at 440 vs. a 5 m deck** | `LEVELS_TOWER_HOMEDAWN_SPEC.md:762` wants ~120 on the Tower. **The Tower does not exist**, so 120 is untested and 440 may be fine or may make `Stalk` a no-op on a small deck | Build the Tower |
| 18 | **Whether the peekhole's `bLightLeaking` channel is sufficient** | §7.2's `[PROPOSED]`. A stationary light source is not modelled anywhere | — |
| 19 | **The `Wander` convergence fix's real period** | §2.4's shape is `[PROPOSED]`; the "shrinking cycles" result is a reasoned expectation, not a measurement | §10.2 row 19 |
| 20 | **That `imgdiff.ps1` is the *only* correct differ in the project** | It is correct and I used it (§0.3). I did not audit every other differ | — |
| 21 | **9.88 % is the floor for *all* scenes** | I measured it on **one** pair, one resolution, one lighting state, one camera (`753×856`, `rt_on_A`/`rt_on_B`). **A darker scene, a heavier scene or a different resolution will have a different floor.** **Re-measure per scene before trusting any row in §10.5** | Per test |

---

## 13. A build order that respects the dependencies

Not a schedule — a **topological order**, so no lane starts something whose prerequisite has not landed. Derived from §11.

```
0. §8.1  death path unified          (no deps · 8 lines · unblocks the death beat AND §6.6)
1. §3.4  step 1  HearingConfig editable  (no deps · zero behaviour delta · unblocks step 2)
2. §3.4  step 2  loudness wire            (deps 1 · makes crouch, sprint and rain exist)
3. §10.6 Exec debug surface          (no deps · converts 9 test rows from [P] to [H])
4. §4.2a MoveToLocation latch         (deps 0 only for testing · makes "stop and listen" exist)
5. §4.2b proximity-kill guard        (deps 0 · makes Retreat safe)
6. §2.3  bClockAwardsWin + trigger   (no deps · kills the standing-still win)
7. §6.4  JumpZ / AirControl          (deps 0 · unblocks the entire Tower)
8. §3.4  step 3  HearingRange=7273   (deps 2 + 6 · the ONLY deliberate change to a shipped level)
9. §9    HUD widgets 1,2,4            (deps 3 for verification only)
10. §9.3  WBP_Subtitle, delete the stub (no deps · 20-line UMG asset)
11.     §7.2 hide volume + breath      (deps 2, 10)
12.     §2.4 Wander convergence        (deps 3 · needs a TargetPoint in L_ParkNight)
13.     levels, chases, cutscenes      (deps 7, 9, 10, 11)
```

**Steps 0, 1, 3, 6 and 10 are free.** No new asset, no new class, no level, no recompile beyond the one already needed. **Between them they fix the standing-still win, make crouch a mechanic, make the death beat possible, and make nine mechanics testable by an agent.** That is the cheapest possible start on a project whose stated blocker is "there is no playable loop and no document for one."

---

*End of `GAMEPLAY_LOOP.md`. Written 2026-09-25 by Agent 3 (wave 3). `GDD.md` was **not** edited. No `Source\`, `Config\`, `Content\`, `Audio\` or `.uproject` file was touched. No editor, Blender, REAPER, UBT build, llama-server or `ask-eyes.ps1` was launched. The one command run was `_staging/imgdiff.ps1` on two existing PNGs, to re-measure the noise floor rather than take it on trust.*
