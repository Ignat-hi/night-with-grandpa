# Grandpa: Charge and Grab Animations in PIE — Diagnosis

**Date:** 2026-09-27
**Author:** orchestrator (main thread), code-and-diagnosis pass
**Scope:** `GNThreat.cpp` / `GNThreat.h` only. Editor, MCP:8000, `Config/`, `Content/`
and every other source file were **not** touched. No build was run (Live Coding mutex is
held by the open editor) — so every C++ change below is compile-reviewed, not
compile-proven. `UNVERIFIED` is used literally and means exactly that.

---

## 1. Verdict up front

| Cycle | Verdict | Where it actually broke |
|---|---|---|
| **Walk** (Stalk) | **Works.** Proven 26.09 (`threat_pie_anim_check.png`). | — |
| **Charge** | **Two real defects, one C++ (fixed here), one test-procedure.** | `bLooping = false` on a 12 s state held the last frame; and the sprint that is supposed to drive it is dead in C++ |
| **Grab** (Attack) | **One real defect, and it is *not* fixable in C++.** | The threat actor is `SetActorHiddenInGame(true)`-ed in the same frame the lunge is issued, so the one-shot can never be rendered |

The objective's leading hypothesis — "check `GNThreat.h` delegate declaration /
`BlueprintAssignable` + BP event node" — is **refuted**. There is no dynamic multicast
delegate on `AGNThreat` at all. See F1.

**The AnimSequences are real.** All four are non-empty, all four import 25 bone tracks,
and all four are bound to the *same* Skeleton as the mesh `BP_Threat` actually
references. There is no failed import and no skeleton mismatch. See F5/F6.

---

## 2. What was measured, and how

Everything below comes from one of four sources, never from memory:

1. **Read in full:** `GNThreat.h`, `GNThreat.cpp`, `GNCharacter.h/.cpp`,
   `GrandpaNightGameMode.h/.cpp`.
2. **Engine source on this machine** (`C:\Users\Ignat\UE5.8\UE_5.8`), cited by
   `file:line`. Every claim about what the engine does is quoted from that source, not
   recalled.
3. **On-disk asset facts** — sizes and mtimes from `Get-ChildItem`, and the string/name
   tables extracted from the `.uasset` binaries. This is how a Blueprint's graph nodes
   and an AnimSequence's Skeleton reference were read without opening the editor.
4. **The live log** `Saved/Logs/NightWithGrandpa.log`.

Not available: the current log contains **no PIE session at all** (zero `PIE:` lines,
zero `[GNLog]` lines, mtime 27.09 09:15). So there is no log evidence either way about
which states were entered during the last run — which is precisely why the missing
instrumentation in F9 had to be added.

---

## 3. Findings

### F1 — There is no `BlueprintAssignable` delegate on the threat. **Hypothesis refuted.**

A module-wide grep for `BlueprintAssignable` returns exactly one hit, and it is not
this class:

```
GNVoiceSubsystem.h:117:  UPROPERTY(BlueprintAssignable, Category = "Voice")
```

`AGNThreat` hands animation over by **call-out**, not by binding:

- `GNThreat.h:231` `UFUNCTION(BlueprintImplementableEvent) void OnStateChanged(EGNThreatState)`
- `GNThreat.cpp:412-413` `SetAnimationMode(AnimationSingleNode)` + `PlayAnimation(...)`
  on the mesh, from C++.

So there is no declaration that *could* be wrong. `OnStateChanged` is implemented in
`BP_Threat` (the name table contains `K2Node_Event_NewState`, F2).

### F2 — The Blueprint's anim graph calls the ENGINE function, not the project's. **Real defect, in the Blueprint.**

`BP_Threat.uasset` (77,735 B, 26.09 00:38:51) name table, filtered:

| Present | Absent |
|---|---|
| `K2Node_Event_NewState`, `K2Node_SwitchEnum` | — |
| `EGNThreatState.{Wander,Stalk,Charge,Attack,Retreat}` (all five) | — |
| `K2Node_CallFunction` | **`PlayAnim`** |
| `PlayAnimation`, `AnimationAsset`, `bLooping` | **`PlayAnimForState`** |
| `GN_Grandpa_Anim_GN_Endo_GN_{Charge,Grab,Walk}` | **category `Grandpa|Anim`** |

`PlayAnim` / `PlayAnimForState` are the two functions declared at `GNThreat.h:202` and
`:210`, both `Category = "Grandpa|Anim"`. Neither the function names nor their category
appear anywhere in the Blueprint package. The five switch branches therefore call the
**engine's** `USkeletalMeshComponent::PlayAnimation(AnimationAsset, bLooping)` — a node
targeting the mesh reference, not the threat.

Consequences:

- The old header comment claiming the BP calls "a function that was never written" was
  **wrong on both counts**. It has been corrected in place (`GNThreat.h:172-195`).
- The BP's anim half is dead weight that fights the C++ path: it re-issues a
  `PlayAnimation` on every state change with whatever is wired to the pin, potentially
  *overriding* the correct sequence that C++ just set. The three sequences it references
  are Charge, Grab and Walk — **`Idle` is not referenced at all**, and the observed
  import order (Charge, Grab, Walk) does not match UPROPERTY declaration order
  (`GNThreat.h:216/219/222/225`), so which reference lands on which property cannot be
  settled from the binary. It is not a defect either way: the C++ auto-resolve
  (`GNThreat.cpp:76-99`) fills any null property by path, so `AnimWander` gets Idle
  regardless. **One click in the editor settles it** — see §6 step 1.

### F3 — The anim-selection switch has all five branches. **Hypothesis refuted.**

`GNThreat.cpp:335-369` (post-edit numbering) enumerates every `EGNThreatState`. The
enum has exactly five values, confirmed independently by `BP_Threat`'s own import of
`EGNThreatState.{Wander,Stalk,Charge,Attack,Retreat}` (F2). The call to `PlayAnim` at
`:376` is **unconditional** — there is no silent-return branch. The observed symptom
cannot come from an unresolved branch.

Note for anyone searching for a "Grab state": **there is no Grab state.**
`EGNThreatState` is Wander/Stalk/Charge/Attack/Retreat; *Grab is the sequence used for
Attack* (`GNThreat.cpp:91-94`, `:360-363`).

### F4 — The `IsAlreadyBound` guard is correct. **Hypothesis refuted.**

`GNThreat.cpp:123-126`. `Perception->OnTargetPerceptionUpdated` is empty at `BeginPlay`
(unless the Blueprint bound something, and F2 shows it did not), so
`IsAlreadyBound` returns false and `AddDynamic` runs. The guard can only *prevent* a
duplicate bind; it cannot suppress the first one. No change made.

### F5 — All four AnimSequences are real. **No failed import.**

```
GN_Grandpa_Anim_GN_Endo_GN_Idle.uasset     47,113 B   14.09 2026 23:04:56
GN_Grandpa_Anim_GN_Endo_GN_Walk.uasset     49,734 B   14.09 2026 23:04:56
GN_Grandpa_Anim_GN_Endo_GN_Charge.uasset   58,788 B   14.09 2026 23:04:56
GN_Grandpa_Anim_GN_Endo_GN_Grab.uasset     46,518 B   14.09 2026 23:04:56
```

The brief warned that "a 2.4 KB AnimSequence may be a failed import". None of these is
near that. Independently, each of the four name tables contains all **25** rig bones as
imported tracks:

```
root_CONTROL, gn_endo_CONTROL, pelvis_CONTROL, spine_01/02/03_CONTROL,
neck_CONTROL, head_CONTROL, jaw_CONTROL,
clavicle/upperarm/forearm/hand/fingers _l_/_r_CONTROL,
thigh/shin/foot _l_/_r_CONTROL
```

plus `AnimNotifyTrack`, `MovieSceneControlRigParameterTrack`, `AnimationSequencerDataModel`,
`ACLAnimBoneCompressionSettings` / `ACLAnimCurveCompressionSettings`, and a
`SourceAnimationName`. An import that produced nothing would carry none of these.

**Frame counts / duration: `UNVERIFIED` on the UE side.** The project's `FPackageFileSummary`
layout for this file version did not parse with a hand-written reader (the header walk
diverges at the custom-version container), so `NumberOfFrames` / `SequenceLength` were
**not** read from the binaries and are not guessed here. Blender-side counts are recorded
in `AGENTS.md` §3.2 (idle 90f, walk 40f, charge 45f, grab 24f at 30 fps → 3.00 / 1.33 /
1.50 / 0.80 s) but that is documentation, not measurement. **§7 closes this in one PIE
run**: the new log line prints the real `GetPlayLength()` per sequence, and the editor's
Animation Sequence panel shows the frame count directly.

### F6 — No skeleton mismatch, and the mesh question is settled.

There is exactly one Skeleton asset on disk:

```
GN_Grandpa_Skeleton.uasset   6,794 B   14.09 2026 23:04:56
```

and all four sequences carry the same hard reference to it:

```
/Script/Engine.Skeleton'/Game/GN_Character/GN_Grandpa_Skeleton.GN_Grandpa_Skeleton'
```

All four also carry the *same* source file, proving one rig and one bake:

```
FbxAnimSequenceImportData RelativeFilename "../../Art/GN_Grandpa.fbx"
                           FileMD5         "708c724653e423a26dcfd97768b55195"
                           Timestamp       "1789408916"
```

`E:\GNight\Art\GN_Grandpa.fbx` (11,941,484 B, 14.09 23:01:56) exists on disk and contains
all four takes (`GN_Endo|GN_Idle`, `|GN_Walk`, `|GN_Charge`, `|GN_Grab`). So: a skeleton
mismatch is **impossible** on disk — there is no second Skeleton for a mismatch to
point at.

**Which mesh does `BP_Threat` reference:** `/Game/GN_Character/GN_Grandpa` — the
**77,400,936 B** asset. The string `GN_Grandpa_v43` does **not** appear anywhere in
`BP_Threat.uasset`. `GN_Grandpa_v43.uasset` (6,410,524 B, 26.09 01:27) is an orphan
re-export from `E:\GNight\Art\GN_Grandpa_v43.fbx` (1,797,308 B, 26.09 00:52) and is a
**trap, not a reference**: the sequences in use were imported from the *other* FBX
against the *other* mesh. Both FBXes do carry all four takes (verified), so switching
`BP_Threat` to the v43 mesh would not lose animations — but it would silently swap the
character for a 6.4 MB one and desynchronise every material pass built against the
77 MB one (`aaa_detail_execution_plan.md` §M1-M3). **Do not repoint it.**

### F7 — CHARGE: the looping flag is wrong. **Real defect, fixed in C++.**

Before:

```cpp
	case EGNThreatState::Charge:
		Sequence = AnimCharge;
		bLooping = false;      // <-- the bug
		break;
```

Engine behaviour, quoted from source — `Engine/Source/Runtime/Engine/Private/Animation/AnimSingleNodeInstanceProxy.cpp:606-614`:

```cpp
			// if it's not looping, just set play to be false when reached to end
			if (!Proxy->bLooping)
			{
				const float CombinedPlayRate = NewPlayRate*Sequence->RateScale;
				if ((CombinedPlayRate < 0.f && Proxy->CurrentTime <= 0.f) || (CombinedPlayRate > 0.f && Proxy->CurrentTime >= Sequence->GetPlayLength()))
				{
					Proxy->SetPlaying(false);
				}
			}
```

A non-looping single-node sequence **stops advancing and holds its last pose**. Charge is
a 12-second state (`GNThreat.cpp:810`) and `GDD.md:168` puts a 20-second chase in it
("Дед в Charge"). So a ~45-frame sequence played once, then froze Grandpa in the
wind-up for the rest of the charge — which is exactly how "the Charge animation is not
playing" presents on screen. Fixed to loop; see §4.3.

### F8 — CHARGE: the sprint that is supposed to drive it is dead in C++. **Real defect, NOT fixed here (Blueprint-owned).**

The trace the brief asked for, from the top:

| Step | Citation |
|---|---|
| Sprint requires the master gate | `GNCharacter.cpp:242` `const bool bWantsSprint = bChaseActive && …` |
| `bChaseActive` defaults false and its only setter is BP-callable | `GNCharacter.h:240`, `GNCharacter.h:101-102` `SetChaseActive` |
| **Nothing in C++ ever calls it** | module-wide grep: single hit, the definition at `GNCharacter.cpp:489` |
| Sprint loudness `0.55 × 3.0 = 1.65` | `GNCharacter.cpp:551-553` |
| Charge threshold `0.75` | `GNThreat.cpp:67` |
| Charge promotion | `GNThreat.cpp:518-519`, `:528` |

So in a PIE session with no Blueprint wiring, the loudness axis tops out at **walk
0.55** (`GNCharacter.h:263`) and never crosses 0.75. **Grandpa cannot enter Charge from
footsteps at all.** This is a *test-procedure* trap as much as a gameplay gap: a PIE
session that only walks will never see Charge, and that is correct behaviour, not a bug.

Charge **is** reachable without any Blueprint wiring, via a landing: `Landed()` emits
`LandingNoiseLoudness = 0.9` (`GNCharacter.h:288`, `GNCharacter.cpp:345`), and
`0.9 ≥ 0.75`. §7 uses that route.

Also note the shipped `HearingRange = 4000` (`GNThreat.h:98`) vs the `[PROPOSED] 7273`
that would deliver the GDD's 40 m / 120 m. Untouched — it is a deliberate, documented
tuning decision, not a bug, and folding it in here would change L_ParkNight's feel.

### F9 — GRAB: the actor is hidden in the same frame the lunge is issued. **Root cause. Not fixable in C++.**

The chain, every hop cited:

| # | What happens | Citation |
|---|---|---|
| 1 | `SetState(Attack)` runs the **whole death path** inside its own switch | `GNThreat.cpp:279-305` |
| 2 | → `Player->TriggerDeath()` | `GNThreat.cpp:302` |
| 3 | → `TriggerDeath` calls `GM->NotifyPlayerDied()` | `GNCharacter.cpp:601` |
| 4 | → `NotifyPlayerDied` → `FinishNight(false)` | `GrandpaNightGameMode.cpp:137-138` |
| 5 | → `FinishNight` → `Threat->SetThreatEnabled(false)` | `GrandpaNightGameMode.cpp:189` |
| 6 | → `SetActorHiddenInGame(!bEnabled)` | `GNThreat.cpp:148` |
| 7 | …**and then** `PlayAnimForState(NewState)` issues the Grab one-shot | `GNThreat.cpp:263` (was `:300` before this pass) |

The lunge is handed to an actor that has already been hidden and had its tick disabled
in the very same frame. No Blueprint edit can make a hidden actor render.

The file already knew about this ordering hazard — for the *voice cue* — and fixed it
there (`GNThreat.cpp:241-243`: "Speak before the state-specific work below, so a cut on
Attack is not masked by the death path running to completion inside this same call").
The animation was never given the same treatment. It now is (§4.2), which is necessary
but **not sufficient**: the hide is the night-over contract, and un-hiding Grandpa is a
presentation decision belonging to `OnAttackLunge` in the Blueprint. Faking that in C++
would mean lying about the game being over. §6 gives the Blueprint procedure.

### F10 — There was no instrumentation at all. **Fixed in C++ (F9 is the reason it mattered).**

`GNThreat.cpp` contained zero `UE_LOG` calls before this pass, and the live log has zero
`[GNLog]` lines and no PIE session. So the three things the brief asks a PIE run to
prove — *state entered*, *animation resolved*, *animation name and blend state* — were
all unobservable. Three log lines now emit them.

---

## 4. C++ changes made

Four hunks, all in the two permitted files. Every line traces to a citation above.

### 4.1 `GNThreat.cpp:6` — include the project's own log category

The project does **not** use `LogTemp` for this; it has a dedicated category declared at
`GNAudioDirector.h:75` (`DECLARE_LOG_CATEGORY_EXTERN(LogGNLog, Log, All)`) and already
logs state names with it at `GNAudioDirector.cpp:490`. The brief's `LogTemp` note is
close but the category is what the codebase actually does, so that is what is used — the
`[GNLog]` marker makes both greppable.

```diff
 #include "Character/GNCharacter.h"
+#include "GNAudioDirector.h"
 #include "GNVoiceSubsystem.h"
```

`GNAudioDirector.h` pulls in only `CoreMinimal.h`, `Subsystems/GameInstanceSubsystem.h`,
`Tickable.h`, `GNGameTypes.h` — no include cycle.

### 4.2 `GNThreat.cpp:236-263` — log the state, and hoist the anim above the death path (F9)

```diff
 	bHasEnteredState = true;
 	State = NewState;
 	StateTimer = 0.0f;
 	FlashlightExposureTimer = 0.0f;
 
+	// SetState is the single funnel for every transition, so one line here is
+	// the complete record of which states were ever entered - which is what the
+	// Charge/Grab investigation needed and did not have.
+	UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat state -> %s"), *UEnum::GetValueAsString(NewState));
+
 	// Speak before the state-specific work below, so a cut on Attack is not
 	// masked by the death path running to completion inside this same call.
 	PlayStateVoiceCue();
+
+	// The animation gets the same treatment, for the same reason, and this is
+	// the fix for Grab. SetState(Attack) runs the entire death path before the
+	// switch below: TriggerDeath (GNCharacter.cpp:564) calls
+	// GM->NotifyPlayerDied (GNCharacter.cpp:601) -> FinishNight(false)
+	// (GrandpaNightGameMode.cpp:138) -> SetThreatEnabled(false)
+	// (GrandpaNightGameMode.cpp:189) -> SetActorHiddenInGame(true)
+	// (GNThreat.cpp:148). Playing the sequence after the switch therefore handed
+	// the lunge to an actor that had already been hidden in the same frame, so
+	// the one-shot could never be rendered. Hoisting it beside the voice cue
+	// puts every presentation channel ahead of the state-specific work.
+	//
+	// This does NOT un-hide the actor, and it must not pretend to: the hide is
+	// the night-over contract, and un-hiding him is a presentation decision for
+	// the Blueprint's OnAttackLunge, not something to fake here. What it does
+	// guarantee is that the sequence resolves while the mesh is still visible
+	// and still ticking, which is the precondition for the Blueprint
+	// presentation to have anything to show. OnStateChanged still runs last, at
+	// the bottom of this function, so the C++-before-Blueprint ordering holds.
+	PlayAnimForState(NewState);
 
 	switch (State)
```

and at the bottom of the same function, the old call site and its now-false comment are
removed — `OnStateChanged(NewState)` stays exactly where it was, so Blueprint event
ordering is unchanged:

```diff
 	if (GM)
 	{
 		GM->NotifyThreatStateChanged(NewState);
 	}
 
-	// The animation is driven from C++, BEFORE the Blueprint event, and not
-	// instead of it. Reason: BP_Threat's switch branches call a function with
-	// unconnected `NewAnimToPlay` pins, so at the moment BlueprintOnStateChanged
-	// runs it would call PlayAnimForState with nothing and change nothing. Doing
-	// it here first means the walk cycle works today, and when the Blueprint pins
-	// get wired up later the Blueprint simply re-issues the same request, which is
-	// idempotent.
-	PlayAnimForState(NewState);
-
 	OnStateChanged(NewState);
 }
```

The removed comment's *reason* was already false (F2: the BP never called
`PlayAnimForState`, and never will now), and its *conclusion* is preserved in the new
comment above the new call site.

### 4.3 `GNThreat.cpp:325-374` — Charge loops, and the resolve is logged (F7, F10)

```diff
-	// Wander/Stalk/Retreat are locomotion cycles and loop. Charge is a committed
-	// one-shot so the wind-up reads as a single burst. Attack maps to Grab (the
+	// Wander/Stalk/Retreat are locomotion cycles and loop. Attack maps to Grab (the
 	// lunge) because there is no separate Attack sequence imported - the four
 	// assets on disk are Idle, Walk, Charge and Grab, and GDD.md pairs the lunge
-	// with the grab.
+	// with the grab. Grab is the ONLY non-looping request here, and it is
+	// non-looping because it is the terminal beat.
@@
 	case EGNThreatState::Charge:
 		Sequence = AnimCharge;
-		bLooping = false;
+		// LOOPS. This was false, and it is why Charge read as "the animation is
+		// not playing": a non-looping single-node sequence stops advancing once
+		// CurrentTime reaches GetPlayLength and leaves its last pose up
+		// (AnimSingleNodeInstanceProxy.cpp:606-614 - "if it's not looping, just
+		// set play to be false when reached to end"). Charge is a 12 s state
+		// (GNThreat.cpp:810) and GDD.md:168 puts a 20-second chase in it, so a
+		// ~45-frame sequence played once and then held its final frame for the
+		// rest of the charge: Grandpa slid to the player frozen in the wind-up.
+		bLooping = true;
 		break;
@@
 	case EGNThreatState::Retreat:
 		Sequence = AnimRetreat;
 		bLooping = true;
 		break;
 	}
 
+	UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat anim resolve state=%s seq=%s looping=%d"),
+		*UEnum::GetValueAsString(NewState),
+		Sequence ? *Sequence->GetName() : TEXT("None"),
+		bLooping ? 1 : 0);
+
 	PlayAnim(Sequence, bLooping);
 }
```

Grab keeps `bLooping = false` — it is the terminal beat and it must not loop.

### 4.4 `GNThreat.cpp:389-437` — the null branch reports, the play line proves (F10)

```diff
-	// Null is the normal state today, not an error: the per-state properties are
-	// only filled in once a level assigns them. Logging once per call would spam
-	// the log every state change, so this is a silent, documented no-op.
+	// Null is not an error - the per-state properties are only filled in once a
+	// level assigns them - but it is the single most useful thing to report,
+	// because a null resolve and a sequence that resolved and then failed to play
+	// look identical from the outside. One warning naming whatever the mesh is
+	// still holding separates the two, and it fires once per state change, not
+	// per frame.
 	if (!NewAnimToPlay)
 	{
+		const UAnimSequence* StillPlaying = GetCurrentAnimSequence();
+		UE_LOG(LogGNLog, Warning, TEXT("[GNLog] threat anim resolve=None, mesh keeps '%s'"),
+			StillPlaying ? *StillPlaying->GetName() : TEXT("None"));
 		return;
 	}
@@
 	ThreatMesh->SetAnimationMode(EAnimationMode::AnimationSingleNode);
 	ThreatMesh->PlayAnimation(NewAnimToPlay, bInLooping);
+
+	// One line carries the whole chain, so `grep "\[GNLog\] threat anim"` in
+	// Saved/Logs answers all three open questions at once: which sequence was
+	// asked for and how long it is, which mode the mesh ended up in, and what
+	// the single-node instance actually holds now that the call has returned.
+	// The last field is the only one that proves playback rather than intent -
+	// it is the same accessor GetCurrentAnimSequence() reports, so it cannot
+	// disagree with the probe. mode is the raw EAnimationMode::Type value
+	// (0 AnimationBlueprint, 1 AnimationSingleNode, 2 AnimationCustomMode);
+	// it is printed numerically because EAnimationMode is a UENUM *namespace*
+	// (SkeletalMeshComponent.h:186-196), not a reflected enum class, so the
+	// UEnum::GetValueAsString path used for the state name does not apply to it.
+	const UAnimSingleNodeInstance* SingleNodeInstance = ThreatMesh->GetSingleNodeInstance();
+	const UAnimationAsset* LiveAsset = SingleNodeInstance ? SingleNodeInstance->GetAnimationAsset() : nullptr;
+	UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat anim play '%s' looping=%d len=%.2fs mode=%d live='%s'"),
+		*NewAnimToPlay->GetName(),
+		bInLooping ? 1 : 0,
+		NewAnimToPlay->GetPlayLength(),
+		static_cast<int32>(ThreatMesh->GetAnimationMode()),
+		LiveAsset ? *LiveAsset->GetName() : TEXT("None"));
 }
```

`mode` is logged numerically on purpose: `EAnimationMode` is a `UENUM()` **namespace**
(`SkeletalMeshComponent.h:186-196`), not an `enum class`, so the
`UEnum::GetValueAsString(<value>)` overload proven at `GNAudioDirector.cpp:490` for
`EGNThreatState` is not guaranteed to apply to it — and this pass cannot compile to
find out. A raw int cast cannot fail to compile.

### 4.5 `GNThreat.h:170-210` — two comments that were false

No behaviour change. The animation block's comment claimed BP_Threat's five branches
call a project function with `NewAnimToPlay` pins; F2 proves they call the engine's
`PlayAnimation` and never referenced `PlayAnim`/`PlayAnimForState` at all. Replaced with
the measured evidence and the corrected reason animation is C++-driven. The
`PlayAnim` doc said "one-shots (Charge/Grab) pass false" — now true only of Grab.

Three stale in-file line references inside the `Attack` block were also corrected
(`:347`/`:371`/`:374`/`GameMode.cpp:101` → `:737`/`:770`/`GNCharacter.cpp:601`/
`GrandpaNightGameMode.cpp:137`). They were already wrong before this pass.

### 4.6 Deliberately **not** changed

- `SetThreatEnabled` / the night-over hide (F9) — that is the death contract, and
  changing it is a design call, not a bug fix.
- `HearingRange` 4000 → 7273 (F8) — documented `[PROPOSED]` tuning, deliberately
  separate (`GNThreat.h:78-96`).
- `bChaseActive` (F8) — Blueprint-owned; §6 step 3 wires it.
- No new UPROPERTY, no config knob, no `#if`, no commented-out block, no TODO.

---

## 5. What the Blueprint has to do

None of this fakes anything in C++; it is the part that is genuinely Blueprint-owned.

### 5.1 Delete the dead anim graph (F2) — highest value, lowest risk

1. Open `Content/GN_Character/BP_Threat.uasset`.
2. Open the **EventGraph**.
3. Find the `On State Changed` event node (`K2Node_Event_NewState`).
4. Follow the wire into the `Switch on EGNThreatState` node and select **all five**
   `Play Animation` nodes (one per case).
5. **Delete all five.** Do not delete the `Switch` itself yet.
6. If the `Switch` is then left with nothing downstream, delete the `Switch` too and
   rewire `On State Changed` to nothing. `OnStateChanged` is a fire-and-forget event;
   an unconnected output pin is legal and correct — C++ already played the sequence
   before this event fires (`GNThreat.cpp:263` runs before `GNThreat.cpp:320`).
7. **Compile and Save.**

Why this is safe and not optional: those five nodes call
`USkeletalMeshComponent::PlayAnimation` with a `bLooping` pin the designer set by hand.
Two of them are wired to `None`. Leaving them in place means a Blueprint re-issue can
overwrite the correct sequence C++ just set — which is how the original
"animToPlay=None" symptom could return at any state change.

### 5.2 Un-hide Grandpa for the lunge (F9) — the actual Grab fix

`SetState(Attack)` hides him at `GNThreat.cpp:148` before the Blueprint event fires, so
C++ cannot show the lunge. Do it from the Blueprint, in this order:

1. `EventGraph` → add an **Event** node, search `On Attack Lunge`, place it. It is
   `BlueprintImplementableEvent` (`GNThreat.h:250`), so it appears with an empty exec
   output and **no implementation** — you write the body yourself.
2. **Immediately** off its exec output, drag a reference to **self** (the Grandpa
   Blueprint) and call **`Set Actor Hidden In Game`** with `New Hidden = false`.
3. Call **`Set Actor Tick Enabled`** with `New Tick Enabled = true`.
4. Call **`Play Anim For State`** with `New State = Attack` and leave it as-is. This is
   a re-issue, not a new mechanism: the sequence is already set and the mesh is already
   in `AnimationSingleNode` mode by the time this event runs, and re-issuing an
   identical request is idempotent (`USkeletalMeshComponent::PlayAnimation` →
   `SetAnimation` resets to frame 0, `SkeletalMeshComponent.cpp:4286-4288`). If you would
   rather not re-issue, delete this step — step 2-3 are what make the already-playing
   sequence visible.
5. Add a **Delay** of 0.6 s, then the existing jumpscare/UI presentation you intend
   (screen flash, camera shake, `OnNightFailed` UI). `OnNightFailed` is a
   `BlueprintImplementableEvent` on the GameMode (`GrandpaNightGameMode.h:61`) and is
   already fired by `FinishNight`.
6. **Compile and Save.**

Steps 2-3 re-enable an actor that C++ deliberately disabled. That is the point: the
night-over state, the death event, the voice line and the GameMode notification are all
already committed by the time this runs — only the *visibility* is being taken back for
half a second so the player sees what killed them.

### 5.3 Open the sprint gate (F8) — without this, Charge is unreachable

1. In the level Blueprint (`L_ParkNight`), find the Blueprint reference to the player
   pawn (`BP_GNCharacter` / `GNCharacter`).
2. When the chase beat starts — `GDD.md:168`, **CHASE_1 (Фаза 1→2)** — call
   **`Set Chase Active`** with `New Active = true` on that reference.
3. Call it again with `false` when the chase ends.

Until this exists, `GNCharacter.cpp:242` keeps `bSprintActive` false forever and the
loudness axis never leaves walk (0.55). Charge will still be reachable via a landing
(0.9) — see §7 — but the sprint route the GDD is built on does not exist.

### 5.4 Settle F2's open question

With `BP_Threat` selected, in the **Details** panel, expand **Grandpa|Anim**. Read
`Anim Wander` / `Anim Stalk` / `Anim Charge` / `Anim Attack` / `Anim Retreat`. The
package references exactly `Charge`, `Grab` and `Walk`, so expect three assignments and
two nulls. If any assignment points at a *different* sequence than the one its state
should use, clear it and let the C++ auto-resolve (`GNThreat.cpp:76-99`) supply the
default. Also check the **Mesh** component's `Animation Data` (legacy single-node data):
the package carries `AnimationAsset` + `bLooping` strings, so it is probably set to one
of those three sequences and will fight the C++ path on every re-register. **Clear it.**

---

## 6. PIE verification procedure

Compile in the editor first (Live Coding: `Ctrl+Alt+F11`, or a full rebuild if the module
is dirty). Then:

### Step 0 — clear the log

Close the editor's Output Log / delete `Saved/Logs/NightWithGrandpa.log` so the greps
below cannot match a previous run.

### Step 1 — baseline (Wander → Stalk)

1. PIE, play from the level's player start.
2. Walk toward Grandpa so a footstep crosses `StalkHearingThreshold` 0.3.

Expected lines:

```
[GNLog] threat state -> EGNThreatState::Wander
[GNLog] threat anim resolve state=EGNThreatState::Wander seq=GN_Grandpa_Anim_GN_Endo_GN_Idle looping=1
[GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=3.00s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'
[GNLog] threat state -> EGNThreatState::Stalk
[GNLog] threat anim resolve state=EGNThreatState::Stalk seq=GN_Grandpa_Anim_GN_Endo_GN_Walk looping=1
[GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Walk' looping=1 len=1.33s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Walk'
```

`len=` is the measurement F5 could not make from the binaries. Record the four values;
they are the real frame counts ÷ frame rate. **If any `len=0.00s`, that sequence is
empty — go to §7's fallback.**

### Step 2 — CHARGE

Two routes; use the first.

**Route A (no Blueprint wiring needed, deterministic).** Get within ~30 m of Grandpa
(audible distance is `HearingRange × loudness` = 4000 × 0.9 = 3600 cm for a landing) and
**jump** (SpaceBar). `Landed()` emits 0.9, which clears `ChargeHearingThreshold` 0.75,
and `GNThreat.cpp:528` promotes on the same stimulus.

**Route B (reliable loop).** Select the `BP_Threat` instance in the level, and in Details
untick **`Charge On Loud Noise`**. Then a normal walk (0.55) stalks, and
`GNThreat.cpp:802`'s `!bChargeOnLoudNoise ||` branch commits to a Charge 2 s later once
the noise goes cold. Re-tick it afterwards.

Expected:

```
[GNLog] threat state -> EGNThreatState::Charge
[GNLog] threat anim resolve state=EGNThreatState::Charge seq=GN_Grandpa_Anim_GN_Endo_GN_Charge looping=1
[GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Charge' looping=1 len=1.50s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Charge'
```

`looping=1` is the fix from §4.3. **Visual check:** take two screenshots 3 s apart during
the charge. Before the fix, both show the same frozen wind-up pose. After it, the
shoulders and legs are in different positions.

**Watch for one thing:** a looping sequence that carries root motion will apply it
again every loop, and single-node instances do extract it
(`FAnimSingleNodeInstanceProxy.cpp:174` `ShouldExtractRootMotion()`). These four are
Blender NLA takes keyed on **pose** bones (`AGENTS.md` §3.2), so root motion should be
zero throughout, and the already-looping Walk proved that in PIE. If the charge ever
walks him backwards off his path, that is a non-zero root track in the sequence, not a
regression in this fix — check the Charge sequence's root track in the editor.

### Step 3 — GRAB

Close to `AttackDistance` 220 cm, or point the flashlight at him inside
`FlashlightLethalRange` 900 cm within the beam cone.

Expected — **this is the decisive pair**:

```
[GNLog] threat state -> EGNThreatState::Attack
[GNLog] threat anim resolve state=EGNThreatState::Attack seq=GN_Grandpa_Anim_GN_Endo_GN_Grab looping=0
[GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Grab' looping=0 len=0.80s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Grab'
```

The log line **appearing** proves the sequence resolved and reached the single-node
instance (F5/F6 are not the problem). A screenshot taken at that moment showing **no
Grandpa** confirms F9 exactly. After §5.2, the same log line plus a visible lunge is the
pass condition.

### Step 4 — the greps

```powershell
# everything this pass added, in order
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern '\[GNLog\] threat'

# only the state funnel - proves which states were actually entered
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern '\[GNLog\] threat state'

# only the play decisions - proves what was issued and what the instance holds
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern '\[GNLog\] threat anim'

# a null assignment anywhere (Warning level, distinct message)
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'threat anim resolve=None'

# the historical symptom: still in Animation Blueprint mode
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern 'Animation Blueprint mode'
```

`mode=1` on every play line means `EAnimationMode::AnimationSingleNode` — the fix from
the earlier probe correction is holding. `mode=0` means something re-armed an
AnimBlueprint; `Animation Blueprint mode` from
`SkeletalMeshComponent.cpp:4307/4327` is the engine's own warning for that.

---

## 7. Fallback: if any sequence reports `len=0.00s` or an empty track list

Not needed on current evidence (F5: all four carry 25 bone tracks and are 46-59 KB), but
this is the recovery path and it uses the project's **measured** importer contract, not
generic advice.

**Source files, both present on disk:**

```
E:\GNight\Art\GN_Grandpa.fbx        11,941,484 B   14.09 2026 23:01:56   <- the four sequences came from this
E:\GNight\Art\WIP\GN_Endo_v44.blend  1,243,260 B   26.09 2026 01:04:10  <- newest saved scene
```

The FBX is the one embedded in all four assets (`RelativeFilename "../../Art/GN_Grandpa.fbx"`,
`FileMD5 708c724653e423a26dcfd97768b55195`). Re-export **over that exact path**, or the
`FbxAnimSequenceImportData` provenance in the new assets will point somewhere else and
`Art/GN_Grandpa_v43.fbx` will drift further out of sync (F6).

**The contract, as measured by what is already in the four working assets:**

| Property | Value | Source |
|---|---|---|
| Axis / scale | **Z-up, centimetres, import scale 1:1** → 189 cm tall | `AGENTS.md` §3.4; `aaa_detail_execution_plan.md:9` |
| Frame rate | **30 fps** (all four anims) | `AGENTS.md` §3.2; `SEQUENCER_BUILD_SPEC.md:387` |
| Takes, all in **one** file | `GN_Endo\|GN_Idle`, `\|GN_Walk`, `\|GN_Charge`, `\|GN_Grab` | the FBX and every asset's `SourceAnimationName` |
| Bone count | **24 bones / 21 skin groups / 3 slots** | `AGENTS.md` §3.4 |
| Material groups | **exactly one `usemtl` group** — multi-group OBJs import unreliably | `park_art_pass_2026-09-26.md:45`; `level_tower_spec_2026-09-27.md:956` |
| UVs | **real per-face UVs** (the face mask is a 30×38 grid of 478 MediaPipe landmarks, UV-baked per face) | `AGENTS.md` §3.2 |
| Compression on import | ACL bone + curve compression | `ACLAnimBoneCompressionSettings` in all four assets |

**Blender 5.2 — File ▸ Export ▸ FBX (Operator panel):**

1. `Include ▸ Object Types`: check **Armature** and **Mesh**. Uncheck Camera, Lamp, Empty.
2. `Include ▸ Limit to Selected`: **off**. `Selected Objects` only: **off**.
3. `Include ▸ Apply Modifiers`: **on** — geometry must be baked so the exporter cannot
   drop the bevels/welds. This is the "apply modifiers at FBX export, re-import, then
   RE-VERIFY 24 bones + 21 skin groups" step in `aaa_detail_execution_plan.md:101-102`.
4. `Include ▸ Use Subdivision`: **off**.
5. `Rigging`: `Armature Bone` = `Deform`, `Import` = **off** (the importer drives it from
   the FBX bone names), `Add Leaf Bones` = **off**, `Primary/Secondary Bone Axis` =
   `Y / X` (Blender default, matches the current bake).
6. `Animation ▸ Bake Animation`: `Apply` = **off** (the mesh must not be re-transformed
   by the exporter), `Force Start-End Keying` = **on**, `NLA Strips` = **on**,
   `All Actions` = **on**, `All Bones` = **on**, `Use Animation Prefs` = **off**,
   `Simplify` = 0.0. This is what produces the four `GN_Endo|GN_*` takes in one file.
7. `Animation ▸ Force Start-End Keying` on, and make sure each action's frame range is
   the full cycle (walk must loop seamlessly — the closed walk cycle is documented at
   `AGENTS.md` §3.2).
8. `Output ▸ Path Mode` = **Copy**, `Embed Media` = **off**. `File Format` = FBX 2018 or
   newer, `Axis Forward` = `-Y`, `Axis Up` = `Z`, `Apply Unit Scale` = 1.00,
   `Apply Scale` = 1.00, `Bake Space Transform` = **off** (scale 1:1 is the whole point).
9. **Smoothing**: `Normal` = **off**, `Tangents and Binormals` = **off**, `Use Mesh
   Modifiers` = **on**, `Keep NLA strips` = **on**, `All Objects` = **off**.

**UE import (double-click the FBX in the Content Browser):**

1. `Import Type` = **Skeletal Mesh**; `Import as Skeletal` **on**; `Import Mesh` **on**;
   `Import Animations` **on**; `Anim Sequence Import Data` **on**; `Import Texture` /
   `Import Materials` **off** (materials are separate 4K assets, `AGENTS.md` §3.4);
   `Skeletal Mesh Import Data ▸ Import Mesh LODs` = 0.
2. `Skeletal Mesh Import Data`: `Normal Import Method` = **Import Normals and Tangents**;
   `Use T0 as Ref Pose` = **on**; `Import Uniform Scale` = **1.000000**; `Convert Scene`
   = **on**; `Force Front X Axis` = **off**.
3. `Skeletal Mesh` import target — **`Import to Existing Skeleton` →
   `GN_Grandpa_Skeleton`**. **Do not create a new one.** A new Skeleton is the only way to
   produce the classic "anim exists but does not play" symptom, and F6 shows there is
   exactly one Skeleton on disk today; a second one would silently break that invariant.
4. `Anim Sequence Import Data`: `Frame Rate` = **30**; `Import Bone Tracks` **on**;
   `Import Curve Tracks` **on**; `Delete Existing Animation Data` = **Do not replace**;
   `Bone Compression Settings` = **`ACL`**, `Curve Compression Settings` = **`ACL`**
   (matches what is in the four current assets).
5. Import. Expect **four** AnimSequences with the same four names, all bound to
   `GN_Grandpa_Skeleton`.
6. Re-run §6 steps 1 and 2 and compare the `len=` values. They must match the numbers
   recorded in §6 step 1.

**Do not** repoint `BP_Threat` to `GN_Grandpa_v43` while doing any of this (F6).

---

## 8. Still `UNVERIFIED` after this pass

- **The C++ changes have not been compiled.** The editor holds the Live Coding mutex, so
  UBT cannot run. They are compile-reviewed against the engine headers on this machine
  (`AnimSingleNodeInstance.h:78` for the `const` accessor,
  `SkeletalMeshComponent.h:1249` for `GetAnimationMode`'s return type,
  `SkeletalMeshComponent.h:186-196` for the `EAnimationMode` namespace,
  `GNAudioDirector.h:75` for the log category) but not compile-proven.
- **AnimSequence frame counts and durations** — see F5. The runtime `len=` field and the
  editor's Animation Sequence panel settle it in one run.
- **Which of `Charge` / `Grab` / `Walk` is pinned to which BP_Threat CDO property** — the
  import table gives the set and the order, not the assignment. §5.4.
- **Whether `GN_Grandpa_v43.uasset` is referenced by anything at all** in the project.
  It is not referenced by `BP_Threat` (F6); nothing else in `Content/GN_Character/`
  references it either (the only other consumer found is `BP_Threat.uasset` itself), but
  a full project-wide asset-reference audit was out of scope.
- **Whether the 12 s Charge cap and the 20 s GDD chase are meant to be the same
  number.** F7 makes Charge loop either way, so nothing depends on it — but the two
  documents disagree and one of them is wrong.
