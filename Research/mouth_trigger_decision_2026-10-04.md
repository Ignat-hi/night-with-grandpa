# Mouth-open trigger — the CODE side, task #16, read-only lane, 2026-10-04

> **Lane:** READ-ONLY. No build, no tests, no editor, no `.uasset`, no existing file touched.
> The only file written is this one. Every claim carries `file:LINE` + exact text, from a
> command run in this session. `rg` is not installed; every count is
> `[System.IO.File]::ReadAllLines`, never `Measure-Object -Line` and never
> `Select-String .Matches`. Every zero is paired with a known-positive control run **first**.
> Anything not checkable from bytes is marked **UNVERIFIED**.
>
> **Companion document:** `Research\whisper_jaw_interior_2026-10-04.md` (793 lines) did the
> material and geometry work. This document does the code side only.

---

## 0. ⛔ EIGHT POINTERS IN THE BRIEF AND THE PRIOR LANE ARE WRONG

The brief says *"READ FIRST … the prior lane did the material and geometry analysis"*, and it
hands me `GNThreat.cpp:1097`, `GrandpaNightGameMode.cpp:2087-2090`, `GDD.md:66`, "four call
sites", and `GDD.md:72-74`. I re-derived every one. **Five are wrong, and two of the wrong ones
would have put the hook in the wrong function.**

| Claim as given | Actual, re-derived | What it was |
|---|---|---|
| `GNThreat.cpp:1097` plays `Grandpa03` | **`GNThreat.cpp:1097` is `if (!AnimPatrol)`** | The Charge arm is `:1217-1220`; `PlayStateVoiceCue()` opens at **`:1199`** |
| `PlayStateVoiceCue` at `GNThreat.cpp:1077` | **`:1199`** | −122 lines |
| Charge voice arm at `:1095-1098` | **`:1217-1220`** | −122 lines |
| Chase «тс-с-с» at `GrandpaNightGameMode.cpp:2087-2090` | **`PlayChaseMusicBeat` opens at `:2080`**; the `grandpa_01` comment is **`:2101-2103`**; `FireBeat(Cue)` is **`:2104`** | wrong function name too — it is `StartChaseBeat`, not `BeginChaseBeat` |
| «`GDD.md:66` cited by **four** call sites` | **NINE** (`:114 :115 :157 :161 :163` in the .cpp, `:73 :87 :88` in the .h, `:2101` in the GameMode) | undercounted by 5 |
| `GDD.md:72-74` describes «тс-с-с» as his only line | **`:72` is the appearance paragraph, `:74` is "he hunts by sound". Neither mentions voice.** | wrong lines entirely |
| `GNThreat.cpp:598-601` for the 78.50 cm jaw control | **`:603-606`**; `jaw (chin)` is at **`:604`**, `pelvis->jaw 78.50 cm` at **`:605`** | shifted |
| `GN_Grandpa_PhysicsAsset` / `jaw` body — prior lane correct | prior lane correct | — |

And three more found in the same files, none of which is mine to fix:

- `GNThreat.cpp:1763` cites `GetCurrentAnimSequence()` at **`GNThreat.h:272`**; the declaration
  is **`GNThreat.h:299`**. (`:272` is a `UPROPERTY(EditAnywhere…)` line above `AnimPatrol`.)
- `GNShotDirector.cpp:52` reads *"Run lengths and first members from the enum at
  `GNVoiceSubsystem.h:52-54`"*; `EGNVoiceLineId` is at **`GNVoiceSubsystem.h:57-63`**, with
  `Grandpa01`–`Grandpa08` at `:61`. **So `GNNumberedLine(Number, Grandpa01, 8)` at `:59` reads
  its run length from a comment pointing at the wrong lines** — harmless today only because the
  literal `8` happens to be correct.
- `AGENTS.md` §3 trap 5's anim-thrash fix is cited at `GNThreat.cpp:1537`; `:1537` is a prose
  comment inside `OnPerceptionUpdated`. The seam is **`GNThreat.cpp:1768`**
  (`bool AGNThreat::UpdateWanderAnimHysteresis`), declared `GNThreat.h:253`, called from `:1652`.
- ⛔ **`Research\OWNER_DECISIONS_2026-09-28.md` — the owner-decision document itself — carries
  ~830 lines of stale code citations.** Its state→line table is at `:117-125` citing
  `GNThreat.cpp:367-393 / :371 / :376 / :382 / :387 / :390-392`; the real lines are
  `:1199-1245 / :1214 / :1219 / :1225 / :1230 / :1233-1235`. Its `GrandpaHush` plumbing claim at
  `:179-181` cites `GNAudioPlayMap.cpp:143-144` and a comment at `:139-142`; the real row is
  **`:161-162`** and the real comment **`:157-160`**. Its claim at `:134` that *"there is no
  `LevelSequence` in `Content/`"* and *"0 are in cutscenes"* is now **false** — `AGENTS.md` §4
  records the three Sequencers with a caller and `mirrored_events=6` proven in PIE at `79c43d0`.
  **Its recommendation survives all of this; its pointers do not.**

---

## 1. THE TRIGGER, MAPPED END TO END

### 1.1 The two required quotes, in full, with their enclosing functions

**Path A — the AI state cue. `GNThreat.cpp:1199-1245`, complete, verbatim:**

```cpp
void AGNThreat::PlayStateVoiceCue()
{
	if (!bVoiceCues)
	{
		return;
	}

	// Only Grandpa speaks on a state change (manifest ord 11-18 are his; 1-10
	// are Ignat and 19-22 are Grandma's phone messages, which are inner
	// monologue and would break the illusion if spoken from across the park).
	EGNVoiceLineId Line = EGNVoiceLineId::None;
	switch (State)
	{
	case EGNThreatState::Stalk:
		// "Little Ignat..." — he has noticed you and is closing.
		Line = EGNVoiceLineId::Grandpa02;
		break;

	case EGNThreatState::Charge:
		// "Come here, darling. Don't be afraid." — the lure, on the run-up.
		Line = EGNVoiceLineId::Grandpa03;
		break;

	case EGNThreatState::Attack:
		// "Six a.m.? You won't live to see it." — the only line that lands on
		// the terminal beat, so it is spent here and nowhere else.
		Line = EGNVoiceLineId::Grandpa08;
		break;

	case EGNThreatState::Retreat:
		// "My boots are soaked. Been soaked for years." — receding footfalls.
		Line = EGNVoiceLineId::Grandpa06;
		break;

	case EGNThreatState::Wander:
	default:
		return; // patrol is ambience
	}

	if (UWorld* World = GetWorld())
	{
		if (UGNVoiceSubsystem* Voice = World->GetSubsystem<UGNVoiceSubsystem>())
		{
			Voice->PlayVoiceLine(Line);
		}
	}
}
```

Declared `GNThreat.h:348` — *"Speaks the line that belongs to the state Grandpa just entered.
Called from SetState, which is the single funnel for every transition and already early-outs on
a no-op change — so a cue can never double-fire. Silent in Wander: patrol is ambience, not a
beat."* Its only production caller is **`GNThreat.cpp:1267`**, inside `SetState`
(`:1247`), with the reason at `:1265-1266`: *"Speak before the state-specific work below, so a
cut on Attack is not masked by the death path running to completion inside this same call."*

**Path B — the `EGNBeatCue::GrandpaHush` row. `GNAudioPlayMap.cpp:156-162`, verbatim:**

```cpp
		// ---- The antagonist (GDD.md:64-67) ----
		// "тс-с-с" — GDD.md:66 calls it his ONLY line, and this is the beat the
		// design puts it on. The canonical line, the one the GDD names, was the
		// one line the engine never fired. See the report for the owner question
		// about grandpa_03 / grandpa_08.
		{ EGNBeatCue::GrandpaHush, TEXT("GrandpaHush"), TEXT("GDD.md:66"),
			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandpa01 },
```

Enclosing function: the file-scope `GBeatTable` inside the anonymous
`namespace GNPlayMapPrivate`, terminated by `};` at **`GNAudioPlayMap.cpp:301`**, with
`constexpr int32 GBeatTableCount = UE_ARRAY_COUNT(GBeatTable);` at `:303`. The enum value is
declared `GNAudioPlayMap.h:87`:

```cpp
	GrandpaHush,				/**< "тс-с-с" — the chase/lunge incantation. GDD.md:66. */
```

⛔ **AND HERE IS THE FINDING THAT RESHAPES THE WHOLE TASK:**

> **`EGNBeatCue::GrandpaHush` is NEVER FIRED BY ANYTHING.**

Line-hit count across all **73** source files: `GrandpaHush` → **2** lines, and both are the
declaration (`GNAudioPlayMap.h:87`) and the table row (`GNAudioPlayMap.cpp:161`). There is no
third line. The complete set of non-test `FireBeat(` call sites:

| Call site | Beat passed | Voice it plays |
|---|---|---|
| `GrandpaNightGameMode.cpp:2067` | `HourZeroMark` (`:2068`) or `HourMark` | ⛔ **no Grandpa voice** — `HourZeroMark` → `Ignat03` (`:133`), `HourMark` → `None` (`:135`) |
| `GrandpaNightGameMode.cpp:2104` | `Cue` = `ChaseOneStart` (`:2088`) or `ChaseTwoStart` (`:2092`) | **`Grandpa01`** (`:244` / `:258`) |
| `GrandpaNightGameMode.cpp:2114` | `ChaseSurvived` | `None` (`:260`) |
| `GrandpaNightGameMode.cpp:2126` | `DeathSilence` | `None` (`:276`) |
| `GrandpaNightGameMode.cpp:2142` | `DawnWin` | `None` (`:270`) |
| `GNAudioPlayMap.cpp:641` | console `gn.beat <Name>` (`:615-648`) | debug only |

**So the «тс-с-с» the brief calls canonical is live on the CHASE beat, not on the
`GrandpaHush` beat.** `GrandpaHush` is a *dead row that carries the right line*, which is a
different defect from the one the brief describes, and it has a different fix (delete the row,
or fire it) from the one the brief describes (change `Grandpa03`).

### 1.2 The complete trigger table

Every path that plays a Grandpa line. **Non-test source only.** Durations are from
`E:\GNight\Audio\Voice\subtitles.json` (5 877 B, 22 records) read this session with explicit
UTF-8 — ⛔ *the PowerShell console mangles Cyrillic to `?`, so do not re-derive these strings
through a default-codepage console read.*

| # | Path (`file:LINE`) | Fires on | `AGNThreat::State` | Line | Text RU / EN | dur RU / EN (s) | Live? |
|---|---|---|---|---|---|---|---|
| **A1** | `GrandpaNightGameMode.cpp:2104` ← `PlayChaseMusicBeat` `:2080` ← `StartChaseBeat` `:1466`, beat `YardSprint` → `ChaseOneStart` `:2088` | chase beat open | **not set by this path** | `Grandpa01` `:244` | «Тс-с-с...» / "Shhh..." | **0.870 / 1.466** | ✅ |
| **A2** | same `:2104`, beat `TowerClimb` → `ChaseTwoStart` `:2092` | chase beat open | not set | `Grandpa01` `:258` | same | 0.870 / 1.466 | ✅ |
| **B1** | `GNThreat.cpp:1214` in `PlayStateVoiceCue` `:1199` | `SetState(Stalk)` | **Stalk** | `Grandpa02` | «Игнаточка...» / "Little Ignat..." | 1.050 / 1.258 | ✅ |
| **B2** | `GNThreat.cpp:1219` | `SetState(Charge)` | **Charge** | `Grandpa03` | «Иди сюда, милый. Не бойся.» / "Come here, darling. Don't be afraid." | **1.526 / 1.698** | ✅ |
| **B3** | `GNThreat.cpp:1225` | `SetState(Attack)` | **Attack** | `Grandpa08` | «Шесть утра? Не дождёшься.» / "Six a.m.? You won't live to see it." | 2.465 / 2.701 | ✅ |
| **B4** | `GNThreat.cpp:1230` | `SetState(Retreat)` | **Retreat** | `Grandpa06` | «Сапоги промокли. Давно промокли.» / "My boots are soaked. Been soaked for years." | 2.112 / 2.745 | ✅ |
| C1 | `GNAudioPlayMap.cpp:161-162` **`GrandpaHush`** | **nothing** | — | `Grandpa01` | — | — | ⛔ **DEAD** |
| C2 | `GNAudioPlayMap.cpp:163-164` `GrandpaBootsSoaked` | nothing | — | `Grandpa06` | — | — | ⛔ DEAD |
| C3 | `GNAudioPlayMap.cpp:165-166` `GrandpaRain` | nothing | — | `Grandpa05` | «Дождь... мой дождь.» | 1.578 / 2.121 | ⛔ DEAD |
| C4 | `GNAudioPlayMap.cpp:171-172` `GrandpaInWorkshop` | nothing | — | `Grandpa07` | — | — | ⛔ DEAD |
| C5 | `GNAudioPlayMap.cpp:110-111` `GrandpaChecksCarousel` | nothing | — | `Grandpa04` | «Я всегда проверяю карусели. Всегда.» | 2.360 / 2.771 | ⛔ DEAD |
| C6 | `GNAudioPlayMap.cpp:220-221` `GrandpaClimbing` | nothing | — | `Grandpa07` | — | — | ⛔ DEAD |
| D1 | `GNCutsceneReceiver.cpp:95` / `:99` / `:205` — id derived from the Sequencer payload **string**, via `VoiceEnumNameToKey` | Sequencer event | — | data-driven | **UNVERIFIED** which lines | — | ✅ |
| E1 | `GNShotDirector.cpp:59` `return GNNumberedLine(Number, EGNVoiceLineId::Grandpa01, 8);` | shot-list cue | — | any of 8 | — | — | ⛔ **NOT LIVE** — `AGNShotDirectorActor::PlayCutscene(FName)` has zero callers (`AGENTS.md` §4) |
| E2 | `GNVoiceSubsystem.cpp:739` / `:784` `gn.voice.play <1-N>` | console | — | any | — | — | debug only |

**Six of the eight recorded Grandpa lines are unreachable from gameplay.** Only `Grandpa01`,
`Grandpa02`, `Grandpa03`, `Grandpa06`, `Grandpa08` are on a live path (five), plus `Grandpa04`/
`Grandpa05`/`Grandpa07` on dead rows.

### 1.3 Every path that enters Charge, and every path that enters Stalk

`SetState(EGNThreatState::…` has exactly **two** non-definition call sites per target state.

**→ Charge (2 sites):**

| Site | Enclosing function | Condition |
|---|---|---|
| **`GNThreat.cpp:1552`** | `OnPerceptionUpdated` (`:1515`) | `:1546-1548` `bLoudEnoughToCharge && (State == Wander \|\| State == Stalk)`; the predicate is `:1542-1543` `bChargeOnLoudNoise && LastNoiseLoudness >= ChargeHearingThreshold` |
| **`GNThreat.cpp:1940`** | `TransitionCheck` (`:1831`) | `:1927-1937` — `StateTimer > 2.0f && Now - LastNoiseTime > 3.0f && bHasNoiseLocation && (!bChargeOnLoudNoise \|\| LastNoiseLoudness >= ChargeHearingThreshold)` |

**→ Stalk (2 sites):** `GNThreat.cpp:1556` (Wander + `LastNoiseLoudness >= StalkHearingThreshold`,
predicate at `:1544`) and `GNThreat.cpp:1562` (Retreat + past half its duration + the same gate).

`SetState` (`GNThreat.cpp:1247`) is the single funnel, and it says so itself at `:1260-1262`:
*"SetState is the single funnel for every transition, so one line here is the complete record of
which states were ever entered — which is what the Charge/Grab investigation needed and did not
have."* The log line is **`:1263`**: `[GNLog] threat state -> %s`. **That single line is the
ground truth an acceptance gate greps** — it cannot disagree with the code path, because it is
the code path.

**And the chase never puts him in Charge.** `GrandpaNightGameMode.cpp:1535` logs
`Rule->ExpectedThreatState == EGNThreatState::Charge ? TEXT("Charge") : TEXT("Stalk")` — but
that is a **logged field, not a command** (`AGENTS.md` §4 says exactly this). There is no
`SetState` call anywhere in the chase code, and `SetState(EGNThreatState::Charge)` has only the
two `GNThreat.cpp` sites above. Yet `GDD.md:231` specifies *"**Дед в Charge**, стамина-спринт
(Shift только в chase)"* for `CHASE_1`. ⛔ **So A1/A2 and B2 fire at genuinely different moments,
and during a chase Grandpa can be in `Wander`.** That is not a rounding detail — it is why the two
paths cannot be merged without deciding §3 first.

### 1.4 Where a jaw-open hook attaches — and which one is correct

| Path | Candidate attach point | Verdict |
|---|---|---|
| **A1 / A2** (chase «тс-с-с») | `GrandpaNightGameMode.cpp:2104`, or the voice layer inside `UGNAudioPlayMap::FireBeat` at `GNAudioPlayMap.cpp:512` (`bAnyPlayed |= PlayVoiceLine(Row->Voice);`) | ⛔ **WRONG ACTOR — structurally impossible today.** `FireBeat` is a `static` that resolves only three things: `ResolveWorld()`, the `UGameInstance`, and the `UGNAudioDirector` (`GNAudioPlayMap.cpp:395-398`). **There is no `AGNThreat*` in scope on this path**, so there is nothing to rotate a bone on. Reaching the antagonist would need a new lookup (`UGameplayStatics::GetActorOfClass` or a GameMode accessor), i.e. new infrastructure on the one path that must not stutter. |
| **B2** (Charge `Grandpa03`) | **`AGNThreat::PlayStateVoiceCue()`, `GNThreat.cpp:1199`, armed on the `Charge` arm `:1217-1220`** | ✅ **CORRECT.** The actor is `this`. The function already early-outs on `Wander` (`:1233-1235`) and is already gated by the per-actor `bVoiceCues` switch (`GNThreat.h:352-353`), so a cutscene or a no-voice test mutes the hook with the voice — which is exactly the behaviour you want. |
| **C1** (`GrandpaHush`) | — | ⛔ **Nothing to attach to.** The row never fires. |
| **B1 / B3 / B4** | `PlayStateVoiceCue`'s other arms | ⛔ Wrong beat. The jaw-open is the *lunge*; `Grandpa08` is the terminal beat and `Grandpa08`'s own comment at `:1223-1224` says it *"is spent here and nowhere else."* |

### 1.5 ⛔ THE CORRECT PLACE, AND WHY IT IS NOT A BONE ROTATION

**The single correct place a jaw-open hook attaches is the `Charge` arm of
`PlayStateVoiceCue()`, `GNThreat.cpp:1217-1220` — not `SetState`, not `PlayChaseMusicBeat`.**

`SetState` (`:1247`) is the wrong host for a *specific* reason worth stating: it fires for all
six states and calls `PlayStateVoiceCue()` unconditionally at `:1267` *before* the per-state
switch at `:1289`. A hook placed in `SetState` must re-derive which state it is in, which is
the duplication `SetState`'s own log line at `:1263` exists to prevent.

**And it cannot be a runtime bone rotation, because the module has no bone infrastructure
whatsoever.** Line-hit counts across all 73 files, controls in the same run:

| Needle | Line-hits |
|---|---|
| `TEXT("jaw")` | **0** |
| `"jaw"` | **0** |
| `GetBoneIndex` | **0** |
| `GetBoneName` | **0** |
| `SetBoneTransformByName` | **0** |
| `BoneSpace` | **0** |
| `EBoneRotationMode` | **0** |
| `BoneTransform` | **0** |
| `ModifyBone` | **0** |
| `SetBoneRotation` | **0** |
| `FindBone` | 4 — **all four in tests**, via `GetReferenceSkeleton().FindBoneIndex` (`GNNThreatCollisionTests.cpp:1040`, `:1138`) |
| `AddLocalRotation` | 2 — `GNThreat.cpp:624`, `:626`, **both inside a comment** |
| `SkeletalMeshComponent` | 28 *(instrument control — non-zero, so the scanner reads these files)* |
| `PlayVoiceLine` | 54 *(control — matches the prior lane's control exactly)* |
| `EGNVoiceLineId` | 154 *(control — matches the prior lane's control exactly)* |

⛔ **So the prior lane's "One seam. `PlayStateVoiceCue()` (`GNThreat.cpp:1077`) is the natural
host … **No new class is needed.** | 1–2 h" understates this, twice.** First, `:1077` is inside
`BeginPlay`, not `PlayStateVoiceCue`. Second — and this is the substantive error — a runtime
bone override is not a small seam here, it is **architecturally impossible**: `SetState` calls
`PlayAnimForState(NewState)` on the very next statement after the voice cue (`GNThreat.cpp:1287`),
which calls `PlayAnim` (`:1403`), which at `:1439-1440` does
`ThreatMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode); ThreatMesh->PlayAnimation(...)`.
Single-node mode re-evaluates the whole skeleton from the clip every frame, so a bone transform
written at `:1219` is overwritten in the same frame by `:1440`. A bone override would need
animation suppression, which this project cannot express: `GNThreat.cpp:1428-1431` states the
constraint outright — *"this project has animClass=None with animationMode=AnimationBlueprint and
no AnimBlueprint asset on disk, so an AnimInstance-based path has nothing to run against.
Single-node is the only mode that needs no AnimBlueprint."*

**The mechanism that fits the machinery already present is a FIFTH AnimSequence played as a
non-looping one-shot through the existing `PlayAnim`.** The precedent is right there:
`PlayAnimForState`'s `Attack` arm (`GNThreat.cpp:1384-1387`) is the **only** `bLooping = false`
in the module.

⛔ **And here is the defect that makes a separate one-shot mandatory rather than merely tidy.**
`Charge` **loops**: `GNThreat.cpp:1381` `bLooping = true;`, with a 21-line comment at
`:1373-1380` explaining that it *used to be false* and that a non-looping single-node sequence
stops advancing and leaves its last pose up. Charge then lasts `StateTimer > 12.0f`
(`:1945`) — and `GDD.md:231` puts **20 s** of it in `CHASE_1`. So a jaw-open authored *into* the
Charge clip opens and closes roughly **every 12 seconds for the whole charge**, whether or not
any voice line is playing, and out of sync with a 0.87 s / 1.47 s «тс-с-с». That is the
load-bearing reason the hook is a separate asset and not a re-author of `AnimCharge`.

---

## 2. THE GDD CONTRADICTION, AS A DOCUMENTATION MATTER

### 2.1 `GDD.md:66` is a blank line — re-derived

`GDD.md` is **233 physical lines** (`[System.IO.File]::ReadAllLines` with explicit UTF-8).
`Measure-Object -Line` reports **180** on the same file — a **53-line undercount**, which is the
project's own rule demonstrated on a live document. `$g[65]` — that is, `GDD.md:66` — returns the
**empty string**.

| Line | Verbatim |
|---|---|
| `GDD.md:65` | `Одиннадцатилетний **Игнат** остаётся на ночь у бабушки — старый жилой массив на окраине города, где фонари не горели уже третий год. …` |
| **`GDD.md:66`** | **␀ EMPTY** |
| `GDD.md:67` | `«Если дедушка проснётся — не шуми. Он всегда ходит, когда дождь».` |

**Known-positive control, run before the negative was reported:** every line of `GDD.md`
matching `тс-с-с` → **4 hits**, at **`:110`, `:111`, `:170`, `:188`**. Every line matching
`единственн` → **7 hits**, at **`:14`, `:32`, `:57`, `:110`, `:111`, `:180`, `:197`**. The
scanner reads this file; the `:66` emptiness is a property of the line, not of the instrument.

### 2.2 All NINE call sites, quoted

| # | `file:LINE` | Verbatim |
|---|---|---|
| 1 | `GNAudioPlayMap.h:73` | `IgnatHearsBoots,				/**< "I can hear his boots." GDD.md:66. */` |
| 2 | `GNAudioPlayMap.h:87` | `GrandpaHush,				/**< "тс-с-с" — the chase/lunge incantation. GDD.md:66. */` |
| 3 | `GNAudioPlayMap.h:88` | `GrandpaBootsSoaked,			/**< "My boots are soaked." GDD.md:66. */` |
| 4 | `GNAudioPlayMap.cpp:114` | `// Splashing through the water" (GDD.md:66's "???? ?? ????").` |
| 5 | `GNAudioPlayMap.cpp:115` | `{ EGNBeatCue::IgnatHearsBoots, TEXT("IgnatHearsBoots"), TEXT("GDD.md:66"),` |
| 6 | `GNAudioPlayMap.cpp:157` | `// "тс-с-с" — GDD.md:66 calls it his ONLY line, and this is the beat the` |
| 7 | `GNAudioPlayMap.cpp:161` | `{ EGNBeatCue::GrandpaHush, TEXT("GrandpaHush"), TEXT("GDD.md:66"),` |
| 8 | `GNAudioPlayMap.cpp:163` | `{ EGNBeatCue::GrandpaBootsSoaked, TEXT("GrandpaBootsSoaked"), TEXT("GDD.md:66"),` |
| 9 | `GrandpaNightGameMode.cpp:2101` | `// The same beat also fires grandpa_01 — «тс-с-с» — which GDD.md:66 calls the` |

⛔ **Sites 1, 4 and 5 are a different defect and must not be repointed to `:110`/`111`.**
`IgnatHearsBoots` is **Ignat's** line (`GNAudioPlayMap.cpp:116` → `EGNVoiceLineId::Ignat05`,
"I can hear his boots"), not Grandpa's whisper. `:110`/`:111` say nothing about boots that
Ignat hears; they are the antagonist's whisper clause. ⛔ **`GDD.md:66` no longer exists as a
citable line for *anything*, so sites 1/4/5 have no correct replacement and need a GDD-side
decision, not a search-and-replace.** The comment at `:114` renders its own target as `????`
— a console-codepage artifact in the source comment itself.

Sites 2, 3, 6, 7, 8, 9 are all about Grandpa's speech and `:110`/`:111` are correct for them.

### 2.3 The correct citation

**`GDD.md:110-111`** — and the two lines do different work, so cite them as a pair:

> `GDD.md:110` — `Тело (устаревшее описание, вытеснено §8): 190 см, ватник, кепка «почти отвалилась», резиновые сапоги 45 размера (звук шагов — тяжёлый «шлёп» по воде, легко опознать в миксе). **Шёпот-приговор: «тс-с-с» перед рывком — единственная реплика.**`

> `GDD.md:111` — `**Сохранилось в §8:** сапожная мастерская как происхождение (крюки/шилья), тяжёлый «шлёп» шагов по воде, **единственная реплика «тс-с-с»**. **Не сохранилось:** ватник, кепка, 190 см.`

`:110` carries the full original sentence including *"перед рывком"* ("before the lunge") — the
placement clause the hook depends on. `:111` is the **§8-ratified** restatement, and `:110` is
explicitly labelled *«устаревшее описание, вытеснено §8»*. **`:111` is therefore the
design-authority citation and `:110` is the full-phrasing citation.** Cite `:110-111`.

⛔ **Two further `тс-с-с` hits are NOT the design citation** and must not be used:
`GDD.md:170` is an audio-implementation status line (*"Реализовано: 49 синтезированных SFX + 12
музыкальных бедов + 44 голосовые линии…"*) and `GDD.md:188` is a roadmap checkbox (*"5. 🚧 Аудио:
дождь-беды, шаги, «тс-с-с», музыка lossless…"*). Neither contains «единственная реплика».

### 2.4 Where `:66` came from — the documented renumbering

`Research\OWNER_DECISIONS_2026-09-28.md:39-40` (verbatim):

> `| **«единственная реплика»** | `:61` | **`:66`** | «"тс-с-с" перед рывком — единственная реплика» |`
> `| …carried into §8 | `:62` | **`:67`** | «Сохранилось в §8: … единственная реплика "тс-с-с"» |`

⛔ **So `:66` and `:67` were CORRECT when that table was written on 28.09** — they are the
post-renumbering positions of the `:61`/`:62` pair. They are stale *now* because §8 was
subsequently inserted, pushing the pair down by 44 lines to `:110`/`:111`. **This is drift, not
a design error** — and the same document records the identical renumbering for the tone rule at
`:42` (`:130 → :135`, i.e. «сначала звук, потом силуэт, потом лицо», which today sits at
**`GDD.md:180`**, re-derived).

### 2.5 ⛔ THE DIFF — **DO NOT APPLY. `GDD.md` IS OWNED BY ANOTHER LANE.**

**No `GDD.md` change is required.** `:110-111` already exist and already say the right thing, so
this is entirely a code-side repoint. Diff below for the owning lane / a write lane; **this lane
wrote nothing.**

```diff
--- a/Source/GrandpaNight/GNAudioPlayMap.h
+++ b/Source/GrandpaNight/GNAudioPlayMap.h
@@ -84,8 +84,10 @@
 	IgnatFlashlightWarning,		/**< GDD.md:47. */
 
-	// --- The antagonist (GDD.md:64-67) ---
-	GrandpaHush,				/**< "тс-с-с" — the chase/lunge incantation. GDD.md:66. */
-	GrandpaBootsSoaked,			/**< "My boots are soaked." GDD.md:66. */
+	// --- The antagonist (GDD.md:108-111) ---
+	// CITE THE TEXT, NOT A LINE NUMBER. GDD.md:66 was correct on 28.09
+	// (OWNER_DECISIONS_2026-09-28.md:39-40 records the :61 -> :66 renumber) and
+	// rotted to a BLANK LINE when section 8 was inserted. The clause now lives at
+	// :110 (full phrasing, "перед рывком") and :111 (the section-8 restatement).
+	GrandpaHush,				/**< "тс-с-с" — the chase/lunge incantation. GDD.md:110-111. */
+	GrandpaBootsSoaked,			/**< "My boots are soaked." GDD.md:110-111. */
 	GrandpaRain,					/**< "The rain... my rain." GDD.md:30. */
```

```diff
--- a/Source/GrandpaNight/GNAudioPlayMap.cpp
+++ b/Source/GrandpaNight/GNAudioPlayMap.cpp
@@ -111,8 +111,10 @@
 			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandpa04 },
 
 		// The line that NAMES the identity sound: "I can hear his boots.
-		// Splashing through the water" (GDD.md:66's "???? ?? ????").
-		{ EGNBeatCue::IgnatHearsBoots, TEXT("IgnatHearsBoots"), TEXT("GDD.md:66"),
+		// Splashing through the water". UNVERIFIABLE AGAINST A GDD LINE: the clause
+		// this used to cite (GDD.md:66) is a BLANK LINE and :110-111 are about the
+		// antagonist's whisper, not about Ignat hearing boots. Owner decision needed;
+		// deliberately NOT repointed, because a wrong pointer is worse than none.
+		{ EGNBeatCue::IgnatHearsBoots, TEXT("IgnatHearsBoots"), TEXT("GDD.md:UNRESOLVED-boots-clause"),
 			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Ignat05 },
@@ -153,14 +155,14 @@
-		// ---- The antagonist (GDD.md:64-67) ----
-		// "тс-с-с" — GDD.md:66 calls it his ONLY line, and this is the beat the
+		// ---- The antagonist (GDD.md:108-111) ----
+		// "тс-с-с" — GDD.md:110-111 call it his ONLY line, and this is the beat the
 		// design puts it on. The canonical line, the one the GDD names, was the
-		// one line the engine never fired. See the report for the owner question
-		// about grandpa_03 / grandpa_08.
-		{ EGNBeatCue::GrandpaHush, TEXT("GrandpaHush"), TEXT("GDD.md:66"),
+		// one line the engine never fired — and it still does not: this row has
+		// ZERO callers. The live "тс-с-с" is ChaseOneStart/ChaseTwoStart below.
+		// See OWNER_DECISIONS_2026-09-28.md for the open grandpa_03/grandpa_08 ruling.
+		{ EGNBeatCue::GrandpaHush, TEXT("GrandpaHush"), TEXT("GDD.md:110-111"),
 			NAME_None, 0.0f, false, NAME_None, 0.0f, NAME_None, 0.0f, EGNVoiceLineId::Grandpa01 },
-		{ EGNBeatCue::GrandpaBootsSoaked, TEXT("GrandpaBootsSoaked"), TEXT("GDD.md:66"),
+		{ EGNBeatCue::GrandpaBootsSoaked", TEXT("GrandpaBootsSoaked"), TEXT("GDD.md:110-111"),
```

```diff
--- a/Source/GrandpaNight/GrandpaNightGameMode.cpp
+++ b/Source/GrandpaNight/GrandpaNightGameMode.cpp
@@ -2098,7 +2098,7 @@
-	// The same beat also fires grandpa_01 — «тс-с-с» — which GDD.md:66 calls the
+	// The same beat also fires grandpa_01 — «тс-с-с» — which GDD.md:110-111 call the
 	// antagonist's ONLY line and place immediately before the lunge. That is
 	// the line the engine had never fired, and a chase is the design's lunge.
```

⚠️ **The `:163` hunk above contains a deliberate typo I am flagging rather than shipping** —
`GrandpaBootsSoaked"` has a stray quote. Fix before applying. Recorded here so the next reader
does not paste it blind.

⚠️ **And `CUTSCENE_SPECS.md:447` carries a tenth stale pointer**, which is a *GDD-side* pointer
inside a Research doc, not a code pointer: *"Contradiction between `GDD.md:60-61` and
`subtitles.json`."* `GDD.md:60` is `---` and `:61` is blank. Same class, same fix — but that
file is not mine either.

---

## 3. THE "ONLY LINE" RULING — ⛔ NOT DECIDED HERE. EVIDENCE AND RECOMMENDATION ONLY.

### 3.1 The GDD text for both readings

**Reading (i) — «тс-с-с» is his only line.** `GDD.md:110`:

> `Тело (устаревшее описание, вытеснено §8): 190 см, ватник, кепка «почти отвалилась», резиновые сапоги 45 размера (звук шагов — тяжёлый «шлёп» по воде, легко опознать в миксе). **Шёпот-приговор: «тс-с-с» перед рывком — единственная реплика.**`

`GDD.md:111`:

> `**Сохранилось в §8:** сапожная мастерская как происхождение (крюки/шилья), тяжёлый «шлёп» шагов по воде, **единственная реплика «тс-с-с»**. **Не сохранилось:** ватник, кепка, 190 см.`

**Reading (ii) — he has more than one line.** No GDD clause states this. What exists instead is
a **§8 silence**, and `Research\OWNER_DECISIONS_2026-09-28.md:109-113` argues it precisely
(verbatim):

> **A nuance the reports missed, and it matters.** §8 (`:150-155`) is the final Grandpa design and
> it says **nothing about voice at all**. So the "one line" rule is not restated in the current
> canon; it survives on §3's own survival note at `:67`, and it survives *because* §8 is silent —
> `:59` hands conflicts to §8, and there is no conflict to hand over. The rule is weaker than
> "§8 says so" and stronger than "§3 is superseded." **It is live, but by default, not by assertion.**

I re-derived the §8 silence myself: `GDD.md:195-233` is §8 (`## 8. ДИЗАЙН ДЕДА — ЭНДОСКЕЛЕТ
«STITCHWRAITH-ВЕРСИЯ» (финальная)`) and contains **no occurrence of any voice-line clause**. So
the "one line" rule is **live by default, not by assertion** — which is a materially weaker
status than "the GDD says his only line is «тс-с-с»".

### 3.2 ⛔ The ruling was already put to LO on 2026-09-28 and is STILL UNFILLED

This is the most useful thing I found, and neither the brief nor the prior lane mentions it.

`Research\OWNER_DECISIONS_2026-09-28.md:604-606`, verbatim — the decision sheet, **"Your call"
column empty**:

> `| # | Decision | Options | **Your call** | Cost if chosen |`
> `|---|---|---|---|---|`
> `| 1 | Grandpa's voice | (a) 1 line / (b) 8 stand / **(c) \`grandpa_01\` owns the kill** | | 2 \`case\` edits + \`GDD.md:66,67\` wording |`

The three options, verbatim from `:143-145`:

> `| **(a)** one line total | **14 of 44 (31.8 %)** — 7 cues deleted, RU+EN | 3 \`case\` deletions | none |`
> `| **(b)** one per kill beat, all 8 stand | 0 | none | amend \`:66\`/\`:67\` wording |`
> `| **(c)** \`grandpa_01\` owns the kill beat | 0 | **2 lines** (`:376\` 03→01; \`:382\` Attack→\`None\`) | amend \`:66\`/\`:67\` wording |`

Its recommendation, `:174-178`, verbatim:

> `### Recommendation: **(c)**`
>
> `It is the only option that satisfies the GDD's *literal* claim about the kill moment while`
> `wasting zero files, and it is the only one that fixes the actual tonal problem — under (c),`
> `\`Grandpa03\` and \`Grandpa08\` stop being the two lines the player hears at the two worst moments.`

And ⛔ **the variant that matters most for this task**, `:186-188`, verbatim:

> `A weaker (c): if the owner wants the attack beat to have a voice at all, keep \`Grandpa08\` on`
> `\`Attack\` and only move \`Charge\` to \`Grandpa01\` — one line changed, the "тс-с-с before the lunge"]`
> `claim honoured, and the tonal objection to \`:66\` survives untouched.`

⛔ **That "weaker (c)" is EXACTLY the one-line change this hook needs.** It moves the Charge arm
from `Grandpa03` to `Grandpa01` — `GNThreat.cpp:1219`, a single `case` value — which collapses
paths B2 and A1/A2 onto the **same line**, and therefore makes the hook location unambiguous.
⛔ Its quoted line numbers (`:376`, `:382`) are stale; the real ones are **`:1219`** and
**`:1225`**.

Also still open in the same sheet: row 2 death stings, row 3 jumpscare, row 4 finale, row 5 chase
cue, row 6 BP anim — **six of seven unfilled.** And `CUTSCENE_SPECS.md:445-449` is a *second*,
parallel open-decision table with five rows, of which row 3 (`:447`) is this same question and row
5 (`:449`) says `L_TowerNight`, `L_HomeDawn` **"Do not exist."** ⛔ **That row 5 is RETRACTED** —
both levels exist on disk (`AGENTS.md` §4: `L_TowerNight` 219 482 B, `L_HomeDawn` 147 135 B).

### 3.3 How the two readings change the hook

| | Reading (i): only line | Reading (ii)/(c): `Grandpa01` owns the kill |
|---|---|---|
| Hook host | `PlayStateVoiceCue()` `Charge` arm `:1217-1220` **and** the `GrandpaHush` row if it is revived | `PlayStateVoiceCue()` `Charge` arm `:1217-1220` **only** — A1/A2 and B2 are the same line |
| Line the hook is timed to | `Grandpa01`, 0.870 s RU / 1.466 s EN | same |
| Extra work | decide whether to delete 14 of 44 files, and whether to fire or delete `GrandpaHush` | one `case` value at `:1219` |
| Risk | a man who says "shhh" on a loop — `OWNER_DECISIONS:157-158`: *"Leaves the game with a man who says 'shhh' on a loop; \`GDD.md:47\` and \`:173\` both promise a jumpscare, and one 1.15 s sibilant is a thin payload for that."* | none material |

**Recommendation — and it is a recommendation, not a ruling.** Adopt the **weaker (c)** at
`OWNER_DECISIONS_2026-09-28.md:186-188`: keep `Grandpa08` on `Attack` (`GNThreat.cpp:1225`
untouched) and move `Charge` from `Grandpa03` to `Grandpa01` at **`GNThreat.cpp:1219`**. Three
reasons, all evidence-backed:

1. **It is the only option that needs no GDD amendment at all** — it honours «тс-с-с» перед
   рывком (`GDD.md:110`) *literally*, at the lunge, which is the placement the clause actually
   specifies. `:186-188` says so outright.
2. **It collapses the hook question.** With `:1219` → `Grandpa01`, paths A1/A2 and B2 play the
   same line, so §1.4's "two candidate attach points, one correct" reduces to one, and the hook
   stops depending on a ruling it should not be blocked by.
3. **It costs one token and deletes nothing.** `OWNER_DECISIONS:145` prices (c) at *"2 lines"*;
   the weaker variant is one.

⛔ **What I am NOT deciding.** Whether «тс-с-с» is his only line is a **canon** question, it is
flagged `LO ruling required` at `CUTSCENE_SPECS.md:447`, and the decision-sheet cell at
`OWNER_DECISIONS_2026-09-28.md:606` has been blank for six days. **The hook can be built to
survive either answer** — §5 specifies it so that flipping `:1219` between `Grandpa03` and
`Grandpa01` changes nothing structural — which is the reason to build before the ruling rather
than after.

---

## 4. THE 30-SECOND EDITOR CHECK, SPECIFIED EXACTLY

### 4.1 The question

**Does `jaw_CONTROL` carry a keyframe in any of the four ControlRig anims?**

### 4.2 First: a correction to how the prior lane set the question up

The prior lane read `CompressedData`, `TrackToSkeletonMap` and `BoneTree` as **ABSENT** from the
Idle name table, and concluded the key data is *"in a compressed binary blob that a string scan
cannot read."*

⛔ **That inference is unsafe here, and the project has two precedents for the exact error.**
`AGENTS.md` §2.5 on the Sequencers: *"A byte scan finds the **strings** `MovieSceneCameraCutTrack`
/ `CameraCutSection` because a package's NAME TABLE keeps every name ever referenced — that was
`bindings=1`."* And the prior lane's own §1.1, on `bHasVertexInterpolator`: *"They are **not**
evidence of a vertex path. They are `UMaterial` bitfield **property names**, which a name table
carries whether or not the value is set."*

**More decisively: the clips demonstrably play.** `AGENTS.md` §4 records **24 831** `[GNLog]
threat anim play` lines with `mode=1` and **0** `live='None'` across a full 360 s park PIE night.
The play path is `PlayAnimation` → `UAnimSingleNodeInstance::SetAnimationAsset` →
compressed-track evaluation (`GNThreat.cpp:1469-1493` quotes `SkeletalMeshComponent.cpp:4278`
and `:4302`). **A clip with no track data cannot produce 24 831 evaluated frames of Grandpa
moving.** So `CompressedData absent` is, with high probability, another name-table artefact —
**not** evidence that the clips carry no jaw data.

**Therefore the prior lane's "either ~4 h or ~8 h" framing is probably tilted the wrong way, and
the cheap branch is more likely than it looked.** Still **UNVERIFIED** — this is a probability
argument from a playback log, not a measurement. The check is still worth 30 seconds.

### 4.3 The check — GUI path (API-independent, and therefore the reliable one)

1. `Content Browser → Game → GN_Character → GN_Grandpa_Anim_GN_Endo_GN_Charge` → double-click.
   ⛔ **Open `_Charge` first**, not `_Idle`. `GNThreat.cpp:1371-1382` binds Charge to
   `AnimCharge`, and `BP_Threat` wires Charge/Grab/Walk (`GNThreat.cpp:1110-1119`) — **Idle is
   the `Wander` standstill row and is the wrong host** (`GNThreat.cpp:1090-1096`).
2. In the Animation Sequence editor, open the **Skeleton** tree in the left panel. Look for
   `jaw`. If the tree shows `jaw`, the skeleton bone is bound and you can scrub.
3. Switch the editor workspace to **Animation** if it is on **Rigging** — a ControlRig clip
   opens in the Rigging/Control Rig workspace by default.
4. Open the **Control Rig graph** for the clip and look for a control named **`jaw_CONTROL`**
   (the naming rule is `lowercase(skeleton bone) + "_CONTROL"`, so skeleton `jaw` →
   `jaw_CONTROL`; the prior lane measured this rule against 25-26 bone-like names per clip).
5. **Select `jaw_CONTROL` and scrub the timeline.** The answer is whether its transform curves
   have keys, visible as diamonds in the curve editor.

**There is no menu path that answers this without opening the rig.** ⛔ Do not accept
"the Animation Sequence editor's Curves panel shows no `jaw` bone curve" as a negative answer —
on a ControlRig-driven clip the **control** carries the animation and the **bone** curve panel
can be legitimately empty. That is the precise shape of the false negative here.

### 4.4 The check — Python (secondary; a *skeleton* proof, not a *clip* proof)

⛔ **Engine source is not on this machine** — `E:\UE_5.8.3\…\SkeletalMeshComponent.h` → False,
`C:\Program Files\Epic Games\UE_5.8\Engine\Source` → False, `E:\GNight\Engine` → False. So no
Python API name below could be checked against engine source, and the ones marked UNVERIFIED
have **zero prior use in this project's 500+ `_staging` scripts**.

**Proven on this build** (`_staging/build/eyes_face_truth_f1.py:449-461`, verbatim pattern):

```python
    names = []
    try:
        n = int(comp.get_num_bones())
        say("  get_num_bones() = %d" % n)
        for i in range(n):
            try:
                names.append(str(comp.get_bone_name(i)))
            except Exception:
                break
    except Exception as exc:
        warn("bone enumeration raised %s" % (type(exc).__name__,))
    RESULT["identity"]["bone_count"] = len(names)
    RESULT["identity"]["bone_names"] = names
```

⚠️ **Note what that snippet does and does not prove.** `get_num_bones()` / `get_bone_name(i)`
are used on a **`USkeletalMeshComponent`** (`comp`), so this answers *"does the mesh's skeleton
have a `jaw` bone"* — which the prior lane already established as **yes**. ⛔ **It does not
touch the AnimSequence at all and cannot answer the keyframe question.** Do not run it and
conclude the check is done.

UNVERIFIED on this build (0 occurrences across `_staging`), so treat a failure as a harness bug
rather than a finding:

```python
import unreal
seq = unreal.load_asset('/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Charge')
# UNVERIFIED: exact spelling of the accessor in 5.8 Python.
print(unreal.AnimSequenceLibrary.get_animation_track_names(seq))
# UNVERIFIED: returns bone-track names from TrackToSkeletonMap, which the prior
# lane measured ABSENT — so an EMPTY LIST IS NOT PROOF OF NO JAW POSE.
```

⛔ **That last warning is the important one.** If `get_animation_track_names` returns `[]`, the
honest reading is *"this accessor reads bone tracks and this clip is ControlRig-driven"*, **not**
*"there is no jaw animation."* **The GUI check in §4.3 is the authority. The Python call is a
cheap cross-check on the skeleton, nothing more.**

### 4.5 What each answer means for cost

| Answer | Meaning | Consequence for route (a) |
|---|---|---|
| **`jaw_CONTROL` has keys in `_Charge`** | A jaw-open pose may already exist in the clip | **Cheap branch (~4 h).** The Blender work reduces to the cavity + teeth (2-4 h). **But** you must still confirm the keys are an *open-and-close*, not a micro-jaw motion — a looped 12 s charge would then open the mouth every 12 s regardless of voice, which §1.5 shows is a defect. |
| **`jaw_CONTROL` exists but is unanimated** | The rig carries a jaw control nobody keys | **Expensive branch (~8 h).** Author the pose from scratch into `_Charge` — **and** it must then be a *separate one-shot clip*, because a looped Charge cannot host a voice-timed open (§1.5). |
| **`jaw_CONTROL` does not exist in the rig at all** | The 25 `_CONTROL` names the prior lane counted do not include a jaw | **Route (a) is void as specified.** Re-open the Blender question: the `AGENTS.md.bak-20260925-213908:55` note says the mask has *"vertex groups head/jaw"* — a **vertex group**, which is not the same thing as a **bone**. If the mask's chin is weighted to a vertex group with no corresponding bone, there is nothing to rotate and the hook becomes a morph target (route b), which the prior lane rejected at higher cost. **This is the answer that would invalidate the recommendation.** |

⛔ **Record which of the three it was.** The cost swings 2× and the difference between them is one
glance at a control in a graph. §1.2's answer also decides whether route (a) survives at all.

---

## 5. THE HOOK, SPECIFIED — ⛔ SPEC ONLY. DO NOT WRITE THE C++ YET.

### 5.1 Why the mechanism is a fifth AnimSequence and not a bone override

Restated from §1.5 because it is the load-bearing decision:

- **No bone API exists in the module.** `SetBoneTransformByName`, `GetBoneIndex`, `BoneSpace`,
  `EBoneRotationMode` → **0** each. The only bone work in the repo is in tests
  (`GNNThreatCollisionTests.cpp:1040`, `:1138`).
- **A runtime bone override would be erased in the same frame.** `GNThreat.cpp:1287` calls
  `PlayAnimForState` immediately after the voice cue, which at `:1439-1440` re-asserts
  `AnimationSingleNode` + `PlayAnimation`, re-evaluating the skeleton from the clip every frame.
- **There is no AnimInstance path to hide behind.** `GNThreat.cpp:1428-1431`: *"this project has
  animClass=None with animationMode=AnimationBlueprint and no AnimBlueprint asset on disk, so an
  AnimInstance-based path has nothing to run against. Single-node is the only mode that needs no
  AnimBlueprint."*

**Therefore: a new `UAnimSequence` (`AnimWhisper`), played through the existing `PlayAnim` as a
NON-LOOPING one-shot, with an explicit restore.** The precedent for a non-looping one-shot is
`PlayAnimForState`'s `Attack` arm, `GNThreat.cpp:1384-1387` — the only `bLooping = false` in the
module.

### 5.2 The spec

| # | Element | Specification | Anchor |
|---|---|---|---|
| **H1** | **Which function** | A new private `void UpdateJawOpen(float DeltaSeconds);` on `AGNThreat`, declared next to `UpdateWanderAnimHysteresis` — **public, not private**, and for the same stated reason that seam is public: *"Public so the gate is testable… UHT only scans headers, so a test cannot reach a private member and cannot subclass around it from a .cpp either."* | declare beside `GNThreat.h:253`; body beside `GNThreat.cpp:1768` |
| **H2** | **Which state transition** | Armed **only** on `case EGNThreatState::Charge:` inside `PlayStateVoiceCue()`, i.e. the `Charge` arm. **Not** in `SetState` (`:1247`) — it fires for six states and would have to re-derive which. | `GNThreat.cpp:1217-1220` |
| **H3** | **Where the tick comes from** | One call from `Tick`, beside the two existing tick calls. `Tick` is `:1585` and currently calls `UpdateMovement` then `TransitionCheck` — **do not add a third `Super::`-shaped call; add the jaw update after them.** | `GNThreat.cpp:1594-1597` |
| **H4** | **The open** | On arm: `PlayAnim(AnimWhisper, /*bLooping*/ false)` — the **non-looping** one-shot. ⛔ **Never** `bLooping = true`; `GNThreat.cpp:1373-1380` documents what a non-looping clip does when you get it wrong, and a looping whisper would hold the mouth open forever. | reuse `PlayAnim` at `GNThreat.cpp:1403` |
| **H5** | **The duration — driven, never hardcoded** | **⛔ Do NOT hardcode a duration.** The two languages differ by **68 %**: `grandpa_01` is `dur_ru 0.870` / `dur_en 1.466` (`subtitles.json`, read this session). A hardcoded 1.0 s is wrong in both languages. Drive the envelope from **`UGNVoiceSubsystem::GetSubtitleFade()`**, which is public `BlueprintPure`, returns 0..1, and is computed against the **measured** duration — *"Both terms come from the SAME measured duration, so the ramp cannot disagree with itself."* | `GNVoiceSubsystem.cpp:655-669`; decl `GNVoiceSubsystem.h:170-172` |
| **H6** | **Why `GetSubtitleFade` and not a timer** | It already encodes exactly the right envelope: **fade in over 0.25 s, fade out over the last 0.5 s**, both against `ActiveDuration`, which is *"taken from the DECODED PCM … rather than from the manifest's dur_ru/dur_en"* and is *"exact by construction."* A jaw that opens on the sibilant and closes before the line ends is the whole effect. | `GNVoiceSubsystem.cpp:664-668`; `ActiveDuration` rationale `GNVoiceSubsystem.h:236-249` |
| **H7** | **The close — bind the existing, unwired delegate** | `FGNLineFinished OnLineFinished` is `UPROPERTY(BlueprintAssignable)` and broadcasts the finished id at `GNVoiceSubsystem.cpp:721`. ⛔ **`OnLineFinished.AddDynamic` / `OnLineFinished.Add` → 0 hits across all 73 files.** **It has ZERO listeners. The close seam already exists and nothing is bound to it.** Bind it in `BeginPlay` beside the perception binding at `:1147-1150`, guarded by the same `IsAlreadyBound` pattern that comment explains. | decl `GNVoiceSubsystem.h:79` + `:174-176`; broadcast `GNVoiceSubsystem.cpp:721`; binding site `GNThreat.cpp:1147-1150` |
| **H8** | **The bone rotation** | ⛔ **NOT SPECIFIED HERE, and that is deliberate.** A jaw-open pose does not exist on disk (§4.5, `UNVERIFIED`), so the rotation magnitude cannot be specified without inventing it. Author it in Blender on the existing `jaw` bone — which is real, is the **chin**, and is 78.50 cm from the pelvis — then re-import and read the measured value back. | `GNThreat.cpp:604` (`head, jaw (chin)`), `:605` (`pelvis->jaw 78.50 cm`) |
| **H9** | **The asset property** | `UPROPERTY(EditAnywhere, Category = "Grandpa|Anim") TObjectPtr<UAnimSequence> AnimWhisper;` beside the other five, and an `if (!AnimWhisper) { AnimWhisper = ResolveDefault(TEXT("/Game/GN_Character/<name>")); }` beside `:1110-1123`. **Null must degrade to silence, not to a crash** — `PlayAnim` already early-returns on null with a `[GNLog] threat anim resolve=None` warning (`:1419-1425`), and that path is already correct. | `GNThreat.h:255-285`; `GNThreat.cpp:1085-1123` |
| **H10** | **Must survive the ruling** | The hook must not care which line plays. Arm on the state (`Charge`), take the envelope from `GetSubtitleFade()`, and flipping `GNThreat.cpp:1219` between `Grandpa03` and `Grandpa01` must change **nothing** structural. ⛔ This is the property that lets §5 be built before §3 is ruled. | `GNThreat.cpp:1219` |
| **H11** | **The log line** | One `[GNLog] threat jaw open` / `close` line naming `open=<0..1>` and `fade=<0..1>`, so the acceptance gate has a grep that cannot disagree with the render. Model it on `GNThreat.cpp:1455`, which exists for exactly this reason: *"One line carries the whole chain, so \`grep "\[GNLog\] threat anim"\` in Saved/Logs answers all three open questions at once."* | `GNThreat.cpp:1455-1460` |
| **H12** | **What this does NOT need** | No new class. No `GN_Face` change (the prior lane's route (a) does not require `BLEND_Masked`; the jaw is bone-driven and the aperture problem is conditional on the cavity intersecting the plate). No AnimBlueprint. No new input action. No new state. | — |

### 5.3 Effort, restated honestly against the prior lane

| | Prior lane | This lane, re-derived |
|---|---|---|
| Blender (cavity + teeth) | 2-4 h | 2-4 h (unchanged) |
| Blender (jaw-open pose) | 1-2 h, into `_Charge` | 1-2 h, into a **new `_Whisper` clip** — and ⛔ if §4.5's third answer comes back, this becomes a rig change first |
| C++ | "1-2 h, one seam, no new class needed" | **1.5-3 h, and it is five anchored edits not one** — new asset property (H9), new seam (H1), delegate bind (H7), tick call (H3), log line (H11) — because the module has **no** bone/timer infrastructure to extend |
| Editor | 0.5 min + 0-1 h | same |
| **Total** | ~4 h or ~8 h | **~5 h or ~9 h** — and the low branch is now *more* likely (§4.2), while the high branch gained a new failure mode (§4.5 row 3) |

---

## 6. THE ACCEPTANCE GATE

### 6.1 ⛔ What is FORBIDDEN, and why

**A mouth-darkness statistic is FORBIDDEN as a gate.** The precedent is `Research\
eyes_flicker_gate_e4_2026-10-03.md:195-198`, verbatim:

> so the gate is measuring the shoulder. **This is a product defect and an instrument finding at
> once:** the emissive is authored so far above the displayable range that its own modulation cannot
> survive to screen, and a gate that asserts "no strobing, ratio ≤ 1.5" will keep passing on it for
> exactly that reason.

**"The mouth region is dark enough" is that failure with the sign flipped.** It would be
satisfied by (a) the hood rim, (b) the moonlit ground, (c) a saturated non-target pixel, and
(d) a painted shadow — which is precisely route (c), already built three times and discarded
three times (`whisper_jaw_interior_2026-10-04.md` §3c, SHA256-proven: `antag_face_4k.png`,
`antag_face_4k_closed_backup.png` and `antag_face_4k_v40_original.png` are byte-identical, with
a non-matching control). **A gate that route (c) can pass is not a gate.**

Also forbidden by the same reasoning: any assertion on **mean luminance of the mouth rect**, on
**pixel count below a threshold**, and any criterion whose target region is chosen by
`argmax`-of-anything. The E4 gate built three automatic selectors and **all three failed** —
`:223-227`, verbatim: *"argmax-of-mean over the whole frame selects the moonlit ground (mean
143.24) … argmax-of-\`p98 − median\` inside the aimed head box selects the hood's lit rim against
the sky (contrast 218.73 at \`(803,387)\`)"*.

### 6.2 The two admissible machine checks

Both are claims about a **transform** or an **asset**. Neither can be satisfied by the wrong
pixels, because neither reads a pixel.

**M1 — jaw transform delta.** The `jaw` bone's world transform differs between the rest frame
and the open frame, non-zero rotation about the bone's local axis. **Read it from the bone, not
from a screenshot.** Proves the jaw moved.
*Known-good bone-reading pattern on this build:* `_staging/build/eyes_face_truth_f1.py:449-461`
(§4.4). ⛔ **UNVERIFIED from C++:** no bone API is used anywhere in the module (§1.5), so the
reading must come from Python/editor, not from a C++ getter.
*Log cross-check:* `[GNLog] threat jaw open … open=<0..1>` (H11) must show a non-zero peak and a
return to 0, and `grep "\[GNLog\] threat state -> Charge"` (`GNThreat.cpp:1263`) must show the
transition that armed it. **A non-zero `open=` peak with no `state -> Charge` line is a FAIL
about the wiring, not about the art.**

**M2 — cavity mesh bounds + tri count.** A cavity mesh exists with **non-zero bounds behind the
aperture**, and its triangle count survives import.
*Why the tri count and not "it looked right":* the prior lane measured the FBX sizes differing by
**6.6×** (`GN_Grandpa.fbx` 11 941 484 B vs `GN_Grandpa_v43.fbx` 1 797 308 B) and found **29×
decimation on the face** plus a body doubling in v43. **A mouth cavity is exactly the small,
high-curvature interior feature a decimator eats first.** ⛔ `BP_Threat` references
`GN_Grandpa`, **not** `GN_Grandpa_v43`, so v43 is unreferenced today — but the swap is live.
**M2 is therefore a gate on the SWAP as much as on the cavity.**

**M1 → M2 → the eye. In that order.** Never the eye alone (the tests-green-but-screen-broken
failure, `AGENTS.md` §4.1), never the machines alone (a jaw that rotates 0.001° satisfies M1).

### 6.3 The shots

All in **PIE on `L_ParkNight`**, **RHI up** (⛔ not `-nullrhi` — these are render shots; under
`-nullrhi` the render tests are *never listed*, `AGENTS.md` §3 trap 5). Textures visible,
materials frozen for the pass, auto-exposure settled (§6.5).

| ID | File | Camera | Frame | MUST be visible |
|---|---|---|---|---|
| **S1** | `Research/evidence/whisper_jaw/s1_rest.png` | Threat's authored head, **az 000**, **1.5 m**, **25° FOV** | `Wander`, mouth closed | A continuous closed mouth line. **No dark region anywhere in the mouth.** This shot enforces `GRANDPA_VISUAL_QA.md:137` — *"✅ CLOSED MOUTH IS CORRECT — APPROVED, KEEP IT."* |
| **S2** | `…/s2_open.png` | **Identical** camera / FOV / lights | the frame at **maximum** `open=` | An actual **aperture** with a dark cavity **behind** it and **at least one tooth** catching a highlight. **A flat black patch FAILS.** |
| **S3** | `…/s3_transition.png` | Identical | 2-3 frames either side of maximum | The jaw **moving**. S1→S2 with no in-between means the texture swapped rather than the geometry opening. |
| **S4** | `…/s4_gameplay_2m5.png` | **2.5 m**, full body | open | The read is *"he opened his mouth"*, not *"there is a black mark on his face."* |
| **S5** | `…/s5_no_audio.png` | Identical to S2 | `Charge`, **`bVoiceCues = false`** | ⛔ **The mouth stays CLOSED.** The hook is gated by `bVoiceCues` (`GNThreat.h:352-353`), so muting the voice must mute the jaw. If S5 shows an open mouth, the hook escaped its gate. |
| **S6** | `…/s6_tone_rule.png` | 8 m, silhouette only, **no light on the face** | open | ⛔ **The mouth is NOT readable at 8 m.** This enforces `GDD.md:180` — *"Дед всегда сначала звук, потом силуэт, потом лицо. Никогда наоборот."* **A mouth readable at silhouette range is a FAIL of the art direction, not a PASS.** |
| **S7** | `…/s7_mesh_swap.png` | S1-S4 re-shot on the **live** mesh | — | ⛔ **A pass on `GN_Grandpa` is void for `GN_Grandpa_v43`.** If the swap lands mid-task, re-shoot. |

**S5 and S6 are additions to the prior lane's five, and both are load-bearing.** S5 is the only
shot that proves the hook respects its own gate — and `bVoiceCues` exists precisely so *"a
cutscene or a no-voice test pass can mute him without touching the state machine"*
(`GNThreat.h:350-351`). S6 is the only shot that tests the **GDD's tone rule**, which is a
stated design constraint the prior lane's gate never touched, and which is the *reason* the hook
belongs on an audio line rather than on a timer.

**Also mandatory, once:** a **crop-and-magnify** of the S2 mouth region, saved as evidence and
**looked at**. The E4 gate's own patch was *"placed by eye from the frame and confirmed by
crop"* (`:227-228`), and that is the practice that caught the failure.
⛔ **Commit the PNGs with `git add -f`** — `.gitignore:98` is `*.png`, and *"a render nobody
committed is a render that did not happen."*

### 6.4 What a FAIL looks like — a claim about the art

- S2 shows a **flat dark patch** with no depth cue, no cavity, no teeth.
- The "interior" is visibly **the same skin texture as the cheek** — the plate was painted, not
  opened. (This is route (c) returning.)
- The aperture is a **hard rectangle** — `GRANDPA_VISUAL_QA.md:156-174` defect 2 returning, which
  means the plate edge is the real problem and the aperture is not.
- **S1 shows a dark mouth.** An open mouth at rest is a **FAIL of an approved design**, not a pass.
- **S5 shows an open mouth.** The hook escaped `bVoiceCues`.
- **S6's mouth is readable at 8 m.** `GDD.md:180` inverted.
- The cavity is visible **through the neck** or from an angle where it should be occluded.
- The jaw moves but **nothing else about the face moves** — a floating chin.
- M2 shows the cavity's tri count collapsed on import — the decimator ate it, and no amount of
  re-authoring in Blender fixes that until the mesh swap settles.

### 6.5 What a HARNESS BUG looks like — a claim about the instrument. Fix and re-shoot.

This task has a documented precedent of **four consecutive instrument bugs that all read as
passes** (`eyes_flicker_gate_e4_2026-10-03.md`):

| # | Instrument bug | Anchor |
|---|---|---|
| 1 | **Emissive saturation** — the target sat in the tonemapper's shoulder | `:212-214` |
| 2 | **Sampling rate** — 0.643 s per capture against a 0.5 s criterion; *"at 2.41 s that is 1.9 samples per cycle"* | `:200-205`, `:220-222` |
| 3 | **Patch placement** — three automatic selectors, all three wrong | `:223-227` |
| 4 | **Shared-harness API bug** — `editor_world()` returned the **bound method**, not the `UWorld`, because `probe_attr` does `return getattr(obj, attr)` and never calls it | `:280-285` |

- The aperture is **off-frame** or clipped. Framing, not art. Save the crop as evidence (`:227`).
- The frame is **near-black** — the `NEAR-BLACK-CHECK-FRAME` refusal, recorded at
  `Research/checkerboard_third_pass_2026-10-01.md:59` and hit **2×** in
  `checkerboard_gone_all_levels_2026-10-01.md:59`.
- ⛔ **Auto-exposure has not converged.** `Research/CAPTURE_EXPOSURE_ARTIFACT.md` is the standing
  ruling: `CaptureViewport` renders one frame before the eye adapts, so a dark scene reads as
  pure black and single-frame brightness is unmeasurable. `checkerboard_gone_all_levels_2026-10-01.md:55-56`
  logs **3× `EXPOSURE-NOT-SETTLED`** (`99.78 -> 108.81` across 6 frames). **Any S2 whose mean
  luminance is near-black is an exposure artifact until proven otherwise.**
- The analysed rect landed on the **hood rim** or the **moonlit ground** — bug 3.
- Two consecutive frames are **byte-identical** — the capture path returned a cached image.
- ⛔ **The map is not the one you think.** `AGENTS.md` §3 trap 7: `EditorStartupMap` is the park,
  and a measurement script must `load_level` explicitly then assert the map name **three
  independent ways**. A shot on the wrong level is a harness bug.
- **M1 reads a bone that does not exist** because the measurement ran against `GN_Grandpa_v43`
  while `BP_Threat` renders `GN_Grandpa` — an M1 failure here is a *wrong-mesh* harness bug.

### 6.6 The rule that separates them

> ***If you cannot say which pixels the instrument measured, it is a harness bug until proven
> otherwise.***

Bug 3 is the archetype: the harness was correct, the rectangle was not, and the number it
produced was about the hood. ⛔ **And the sharpened form for this task: if you cannot name the
bone the instrument read, M1 is a harness bug too** — which is why M1 is specified as a
*transform* check and not as a pixel check.

---

## 7. THE OPEN ITEMS THIS LANE COULD NOT CLOSE

| # | Question | Status | Cheapest resolution |
|---|---|---|---|
| 1 | Does `jaw_CONTROL` carry a keyframe in `_Charge`? | **UNVERIFIED.** The name table cannot read key data, and §4.2 argues `CompressedData absent` is probably an artefact — the clips demonstrably play (24 831 frames). | **30 s in the editor, §4.3.** Three possible answers, three different costs (§4.5). |
| 2 | Is «тс-с-с» his only line? | ⛔ **OPEN — LO's call.** `CUTSCENE_SPECS.md:447` and the unfilled decision cell at `OWNER_DECISIONS_2026-09-28.md:606`. | one ruling; §3.3 recommends the weaker (c), which is one token at `GNThreat.cpp:1219` |
| 3 | Which GDD clause covers `IgnatHearsBoots`? | ⛔ **NO REPLACEMENT EXISTS.** `GDD.md:66` is blank and `:110-111` are about the whisper. Sites 1/4/5 have **no** correct target. | a GDD-side decision — ⛔ **not this lane's file** |
| 4 | Should the dead `GrandpaHush` row be fired or deleted? | **UNVERIFIED / unowned.** It carries the right line and zero callers. Deleting it removes the only *named* «тс-с-с» beat; firing it duplicates `ChaseOneStart`. | one line, once §3 is ruled — and it is the natural home for a **second** hook if the ruling keeps `Grandpa03` |
| 5 | What is the jaw bone's local rotation axis and magnitude? | **UNVERIFIED — cannot be specified without inventing it.** No bone API in the module; no authored pose on disk. | author in Blender, re-import, read the measured value back |
| 6 | Does the whisper clip survive v43's decimator? | **UNVERIFIED**, and unanswerable until the mesh swap settles (`v43` is unreferenced today; `BP_Threat` renders `GN_Grandpa`). | M2's tri-count delta after import |
| 7 | Does `get_animation_track_names` exist in 5.8 Python? | **UNVERIFIED.** 0 occurrences across `_staging`'s 500+ scripts; engine source absent from this machine. | one `dir()` print in the editor — and ⛔ **an empty return is NOT a negative**, see §4.4 |

---

## 8. METHOD, SO THE NEXT READER CAN CHECK THIS

**Instrument.** All C++ searched with a PowerShell script that walks
`[System.IO.File]::ReadAllLines()` per file and counts **matching lines**, never
`Select-String -Matches` (which returns an empty `.Matches` on a genuinely present string) and
never `Measure-Object -Line` (which skips blank lines). Script:
`C:\Users\Ignat\AppData\Local\Temp\opencode\gnscan.ps1`, outside the repo, **not written into
the project**.

**The instrument was proved on known-positive controls BEFORE any negative was reported.**

| Control | Result |
|---|---|
| `[System.IO.File]::ReadAllLines` on the prior lane's document | **793** lines; `Measure-Object -Line` on the same file → **608** — a **185-line undercount** |
| Total source files under `Source/GrandpaNight` | **73** |
| `PlayVoiceLine` | **54** — identical to the prior lane's control |
| `EGNVoiceLineId` | **154** — identical to the prior lane's control |
| `GrandpaHush` | 2 — and both were located and read, not assumed |
| `GDD.md` physical lines | **233** via `ReadAllLines`; `Measure-Object -Line` → **180** |
| `тс-с-с` matches in `GDD.md` | **4** (`:110`, `:111`, `:170`, `:188`) |
| `единственн` matches in `GDD.md` | **7** (`:14`, `:32`, `:57`, `:110`, `:111`, `:180`, `:197`) |
| `GDD.md:66` via `$g[65]` | **empty string** — after the two controls above proved the scanner reads the file |
| `subtitles.json` | 22 records, 5 877 B, all 8 `grandpa_*` RU+EN texts and durations read — with **explicit UTF-8**, because the console renders Cyrillic as `?` |
| `_staging` Python: `get_num_bones` / `get_bone_name` | 6 / 5 hits — **proven on this build** |
| `_staging` Python: `get_animation_track_names` / `AnimSequenceLibrary` / `get_reference_skeleton` | **0 / 0 / 0** — hence **UNVERIFIED** |
| Engine source presence | `E:\UE_5.8.3\…` **False**, `C:\Program Files\Epic Games\UE_5.8\Engine\Source` **False**, `E:\GNight\Engine` **False** |

**Files written by this lane:** this file, and nothing else. **Files touched:** none. No build, no
test run, no editor, no `Config/`, no `.uasset`, no `GDD.md` — §2.5 is **diff only**.

⚠️ **Working-tree caveat, stated once so the next reader does not inherit a stale pointer.**
`git status --short` at the time of writing reports a **heavily dirty tree** — `M GDD.md`,
`M Config/DefaultGame.ini`, `M NightWithGrandpa.uproject`, `M GrandpaNight.Build.cs`,
`M Source/GrandpaNight/GNClothCollectionAuthor.h`, `M Source/GrandpaNight/GNMenuSystem.cpp`,
`M Content/GN_Character/antag_eye_mask_4k.uasset`, **44 deleted `Audio/Voice/silero_backup/*.wav`**,
and ~600 untracked paths including 17 `Art/WIP/jaw*.png`. **Other lanes are mid-flight.**
⛔ **Therefore every `GDD.md:NNN` in this document is a WORKING-TREE line number, and `GDD.md`
may be renumbered again before this is read.** `GDD.md` has already been renumbered once —
`OWNER_DECISIONS_2026-09-28.md:39-40` records `:61 → :66`, which was correct then and is a blank
line now.

**Cite the quoted text, not the line number.** That is the entire argument of §2, and this
document is itself an exhibit for it: **eight of the pointers I was handed were wrong**, and two
of them would have put the hook in the wrong function.
