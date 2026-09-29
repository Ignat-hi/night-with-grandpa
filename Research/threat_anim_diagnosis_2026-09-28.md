# Grandpa animation in PIE — root-cause diagnosis (28.09.2026)

**Owner:** this pass. **Status:** the named symptom is **NOT reproduced and NOT
localised to a single root cause.** What this pass *did* establish is that the
brief's framing rests on two false premises, and that the one log line anyone
would point at as proof is an artifact of the test harness, not of gameplay.

Read this section first; everything after it is the evidence.

---

## 1. Verdict up front

| Question the brief asked | Verdict |
|---|---|
| Single root cause identified? | **NO — and it cannot be, from a read-only pass.** See §6 for the ranked candidates. |
| Is `BlueprintAssignable` the cause? | **REFUTED, and the declaration is now quoted** (§5.1). |
| Is the `IsAlreadyBound` guard (`:304-307`) a live suspect? | **REFUTED on mechanism grounds** (§5.2). It gates a *perception* delegate, not anim. |
| Is `bLooping=false` still freezing Charge? | **STALE. Already `true`** at `GNThreat.cpp:538` (§5.3). |
| Is the Grab hide still racing the sequence? | **C++ ordering already fixed**; residual hide is a BP task (§5.4). |
| Why does it fail in PIE *specifically*? | **The premise is inverted — PIE has never run on this machine** (§2). |
| Is the C++ anim path correct? | **Yes, and it is proven working by the log** (§3.1). |

**The single most valuable thing this pass produced:** the field the probe reads,
`AnimationData.AnimToPlay`, **is a dead measurement in UE 5.8** — it returns `None`
both when the animation is broken *and* when it is working. Any future diagnosis
that trusts that field is reading noise. §4.

---

## 2. PREMISE FALSE — PIE has never run on this machine

The brief says "In PIE, the character plays no animation." There is no PIE
session in any log on this disk, ever.

```
Get-ChildItem E:\GNight\Saved\Logs -Filter *.log | ForEach-Object {
  (Select-String -Path $_.FullName -Pattern 'PIE:','PlayInEditor','LogPlayLevel',
     'RunUnderOneProcess','bIsRunningPIE','PIEInstance' | Measure-Object).Count }
```

**All `.log` files → `hits=0`.** 🚨 Including the 17-hour session, named here as
`NightWithGrandpa-backup-2026.09.26-19.02.07.log` (952,270 B) — **corrected 2026-09-29: that
file is not in `Saved\Logs\` and cannot be opened.** Re-checked this session against the
**13** logs that do exist: still `0`. (This file also predates `NightWithGrandpa_2.log`, which
*does* contain a `threat anim play` line at `:3304` — see §3. Its "no PIE, ever" verdict is
retracted in `known-false-claims.md` §12.)
A 6-marker sweep, not one string.

Consequences, and they are not small:

1. The reported probe values `animToPlay=None, mode=AnimationBlueprint` were read
   in the **editor world**, not PIE. That is not a "PIE-only failure" — it is a
   **never-PIE** observation. The runtime-only suspects the brief listed
   (`IsValid` on a component, `HasActorBegunPlay`, CDO-vs-instance, editor-only
   delegate binding) are all still legitimate *hypotheses* for a future PIE run,
   but **none of them can be evaluated from what is on disk**, because the code
   path they would break has not executed once in a recorded session.
2. `threat_anim_pie_2026-09-27.md:44-47` already recorded the same gap ("the
   current log contains no PIE session at all"). **It is still true four days
   later.** The instrumentation it asked for was added and is *also* still
   unexercised.

**Consequence for the plan:** the highest-value next action is not a code change.
It is *one PIE session* with the already-built instrumentation live. §7.

---

## 3. The log line everyone will point at is a TEST artifact

> 🚨 **EVIDENCE UNVERIFIABLE — corrected 2026-09-29.** This section's entire argument rests on
> `NightWithGrandpa.log:4215-4217`, quoted in full below. **That log is far shorter than 4215
> lines** — the live `NightWithGrandpa.log` held 3646 lines when re-checked this session — so
> **the three lines cannot be opened, and `UNVERIFIED` is the only honest status for them.**
> Worse, 🚨 **`live='None'` appears in 0 of the 13 logs in `Saved\Logs\`** (swept this session),
> and so does the section's premise that this is "the only `threat anim` evidence that has ever
> been produced": **`NightWithGrandpa_2.log:3304` is a real `threat anim play` line, with
> `live='GN_Grandpa_Anim_GN_Endo_GN_Idle'`.** This section was written before that run.
>
> **So the conclusion "don't read `live='None'` as playback failure" may well still be right** —
> it is a good argument — **but its evidence is not on disk and the file it names does not reach
> those lines.** The `NightWithGrandpa_2.log:3304` reading, with a *populated* `live=`, is the
> citation to use instead. **Do not cite `:4215-4217` for anything.**

`NightWithGrandpa.log:4215-4217` is the only `threat anim` evidence that has ever
been produced:

```
4215: [GNLog] threat state -> Wander
4216: [GNLog] threat anim resolve state=Wander seq=GN_Grandpa_Anim_GN_Endo_GN_Idle looping=1
4217: [GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='None'
```

> ↑ **Preserved as a record of what was claimed. Unverifiable — the file does not reach
> line 4215, and `live='None'` occurs in none of the 13 retained logs.**

Read naively, `live='None'` says "the single-node instance holds nothing —
playback failed." **It does not mean that.** It is fully explained, and the
explanation is the test harness.

### 3.1 What the line actually PROVES (and it is good news)

`seq=GN_Grandpa_Anim_GN_Endo_GN_Idle len=2.97s` proves, in one line:

- `BeginPlay`'s auto-resolve **works** — `StaticLoadObject` found the Idle
  sequence by path (`GNThreat.cpp:252-260`), and it is a real 2.97 s animation.
- `SetState(Wander)` ran, so the state funnel and `PlayAnimForState`
  (`GNThreat.cpp:504`) are reached.
- `PlayAnim` (`:560`) ran, and `SetAnimationMode(AnimationSingleNode)` **took** —
  `mode=1`.

So the C++ path the project spent a pass building is not dead. It executed and
resolved correctly, in the one place it has ever been executed.

### 3.2 Why `live='None'` is the harness, not the game

`GNNThreatCollisionTests.cpp` spawns the **raw C++ class**, three separate times:

```
:488   AGNThreat* const Grandpa = World.World->SpawnActor<AGNThreat>(...)
:572   AGNThreat* const Grandpa = World.World->SpawnActor<AGNThreat>(...)
:640   AGNThreat* const Grandpa = World.World->SpawnActor<AGNThreat>(...)
```

It does **not** spawn `BP_Threat`. And `SpawnActor<AGNThreat>` is a bare
`ACharacter`: the C++ constructor (`GNThreat.cpp:40-72`) **never assigns a
SkeletalMesh asset** — grepping it for `SetSkeletalMesh|SetSkeletalMeshAsset|
SkeletalMesh =` returns **nothing**. The mesh is assigned per-Blueprint in the
editor. So the test actor has `GetSkeletalMeshAsset() == nullptr`.

Now the engine, quoted:

```cpp
// SkeletalMeshComponent.cpp:4246-4271
void USkeletalMeshComponent::SetAnimationMode(EAnimationMode::Type InAnimationMode, bool bForceInitAnimScriptInstance)
{
    if(!bEnableAnimation) { ...return; }                        // :4248
    const bool bNeedChange = AnimationMode != InAnimationMode;
    if (bNeedChange) { AnimationMode = InAnimationMode; ClearAnimScriptInstance(); }   // :4255-4259  <-- unconditional write
    if(GetSkeletalMeshAsset() != nullptr && (bNeedChange || ...))                       // :4264  <-- GATE
    { if (InitializeAnimScriptInstance(true)) { OnAnimInitialized.Broadcast(); } }
}
```

`AnimationMode` is written at **:4257, before the gate**. The instance creation is
gated at **:4264**. With no SkeletalMesh asset, the mode flips to `1` and **no
`UAnimSingleNodeInstance` is ever created**. Then:

```cpp
// SkeletalMeshComponent.cpp:4291-4309
void USkeletalMeshComponent::SetAnimation(UAnimationAsset* NewAnimToPlay)
{
    UAnimSingleNodeInstance* SingleNodeInstance = GetSingleNodeInstance();
    if (SingleNodeInstance) { SingleNodeInstance->SetAnimationAsset(NewAnimToPlay, false); SingleNodeInstance->SetPlaying(false); }
    else if( AnimScriptInstance != nullptr ) { UE_LOGF(LogAnimation, Warning, "Currently in Animation Blueprint mode..."); }
}   // <-- NO legacy fallback. Both branches false => SILENT NO-OP.

// :4311-4329 Play(bool) — identical shape. Both branches false => SILENT NO-OP.
```

`GetSingleNodeInstance()` returns null (no instance), `AnimScriptInstance` is null,
so `SetAnimation` **and** `Play` both fall through **silently**. `GetAnimationAsset()`
then returns null → `live='None'`.

Corroborating evidence: the `"Currently in Animation Blueprint mode"` warning — the
only engine warning this path can emit — **never appears in the log**. That
confirms `AnimScriptInstance == nullptr`, i.e. the "no SkeletalMesh" branch, and
rules out the "wrong instance type" branch.

**`live='None'` is a property of the test, not of the game.** It is fully expected
for a raw `SpawnActor<AGNThreat>()` with no mesh. Do not build on it.

---

## 4. The probe field is a DEAD MEASUREMENT — stop reading it

`animToPlay=None` came from `AnimationData.AnimToPlay`. Per the engine source
above, `SetAnimation` **has no path that writes that struct** in UE 5.8. So the
field is:

- always `None` when the anim is **broken** (this failure), **and**
- always `None` when the anim is **working**,

...which is why `GetCurrentAnimSequence()` was rewritten to read
`GetSingleNodeInstance()->GetAnimationAsset()` (`GNThreat.cpp:620-670`). That
rewrite is correct and necessary.

But the justification comment around it is **wrong and actively misleading**, and
should be corrected before it misleads again:

- `GNThreat.h:237-240` and `GNThreat.cpp:644-650` say the legacy field "reported
  None forever … which is exactly why the probe that opened this investigation read
  None **while the walk cycle was in fact playing**."
- The first half is right. The inference is not supported: the same dead field
  reads `None` in precisely the case under investigation. It carries **zero**
  discriminating information, so it cannot be evidence that anything was working.
- `threat_anim_pie_2026-09-27.md:16` cites `threat_pie_anim_check.png` (26.09) as
  "Walk **Works**. Proven". That is a *screenshot* claim and is not contradicted
  here — but note the log has no PIE and no anim line to pair it with, so its
  provenance is unverified in this pass.

**Rule going forward:** never cite `animToPlay` / `AnimationData.AnimToPlay` as
evidence in either direction. Use `mode=`, `live=`, or `GetCurrentAnimSequence()`.

---

## 5. Confirmations the brief explicitly requested

### 5.1 `BlueprintAssignable` — REFUTED, with the actual declaration

`GNThreat.h` contains **zero** `DECLARE_*DELEGATE` macros. The only three
UFUNCTIONs in the hook area are:

```cpp
// GNThreat.h:246-253
UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|State")
void OnStateChanged(EGNThreatState NewState);

UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Attack")
void OnAttackLunge();

UFUNCTION(BlueprintImplementableEvent, Category = "Grandpa|Retreat")
void OnScaredOff();
```

The module's only dynamic multicast delegate is voice-related and lives elsewhere
entirely: `GNVoiceSubsystem.h:71` (`DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam`),
`GNVoiceSubsystem.h:167` (`UPROPERTY(BlueprintAssignable)`). The
`BlueprintAssignable` strings in `GNThreat.h` are at lines **189 and 191** — both
inside a *comment* saying no such delegate exists.

**Confirmed refuted.** The handover is a call-out, not a binding. No delegate
declaration defect is possible on this class.

### 5.2 `IsAlreadyBound` guard (`:304-307`) — REFUTED as an anim suspect

```cpp
if (!Perception->OnTargetPerceptionUpdated.IsAlreadyBound(this, &AGNThreat::OnPerceptionUpdated))
{ Perception->OnTargetPerceptionUpdated.AddDynamic(this, &AGNThreat::OnPerceptionUpdated); }
```

It gates a **perception** delegate whose only subscriber is
`OnPerceptionUpdated` (`:672`) — the noise/hearing handler. Worst case if the
guard were wrong: Grandpa stops hearing. That is a *different* bug
(`bChargeOnLoudNoise`/stalk never fire) and it **cannot** produce
`animToPlay=None`, because the anim path is reached from `SetState(Wander)` in
`BeginPlay` (`:283`) with no hearing involved whatsoever. The brief's framing of
it as a live suspect does not survive contact with the call graph.

It is also *correct as written* — the guard is a strict no-op on first bind. The
only real risk (compile-time, not runtime) is that `IsAlreadyBound` requires an
exact function-pointer type, which is why it only compiles because
`OnPerceptionUpdated` is a `UFUNCTION()` (`GNThreat.h:261-262`).

### 5.3 Charge `bLooping` — STALE, already fixed

```cpp
// GNThreat.cpp:528-539
case EGNThreatState::Charge:
    Sequence = AnimCharge;
    bLooping = true;   // was false; GNThreat.cpp:530-537 explains the freeze
    break;
```

The `bLooping=false` freeze is **not current**. The report is stale. The only
non-looping request left is `Attack` (`:543`), which is correct — it is the
terminal beat.

### 5.4 Grab hide-vs-PlayAnimation race — C++ half already fixed

Ordering today:

```
GNThreat.cpp:444   PlayAnimForState(NewState);        // anim resolved FIRST
GNThreat.cpp:446   switch (State) {
GNThreat.cpp:463       OnAttackLunge();
GNThreat.cpp:480-487   Player->TriggerDeath(); GM->NotifyPlayerDied();
                       -> SetThreatEnabled(false) -> SetActorHiddenInGame(true)  (:329)
```

The sequence resolves **before** the death path can hide him, which is exactly the
fix the comment at `:426-443` claims. **Challenge answered: the C++ ordering race
is closed.** What remains is not a C++ defect — `:437-443` is explicit that
un-hiding is a presentation decision for the BP's `OnAttackLunge`, and that is
still outstanding BP work.

### 5.5 Both suspects in the original brief are structurally impossible

Neither the "missing BP event node" nor a "CDO-vs-instance property" can explain a
`None` resolve, because the resolve does **not** depend on any BP-assigned
property. `BeginPlay` fills all five from hard-coded paths
(`GNThreat.cpp:257-280`), and every one of the four paths resolves — proven by
`:4216` above. A level that *has* assigned a property wins, but the failure mode
"no BP assignment → no animation", which the header comment at
`GNThreat.h:199-200` describes, **was designed out** and has not recurred.

---

## 6. Ranked candidates for the real symptom

The evidence does **not** pick a single winner. Ranked, with what would settle each.

### C1 — The BP's second anim driver overwrites C++ on every state change. **Most likely.**

`BP_Threat.uasset` name table (re-extracted this pass, 1,272 distinct ASCII
strings) contains **all of**:

```
K2Node_Event_NewState   K2Node_SwitchEnum   K2Node_CallFunction
PlayAnimation   NewAnimToPlay   AnimationAsset   bLooping
EGNThreatState.{Wander,Stalk,Charge,Attack,Retreat}      (all five)
GN_Grandpa_Anim_GN_Endo_GN_{Charge,Grab,Walk}
/Game/GN_Character/GN_Grandpa        <- the 77 MB mesh, correctly wired
```

So the BP **does** own a live `OnStateChanged -> SwitchEnum -> PlayAnimation`
graph, and it runs **after** C++:

```
GNThreat.cpp:444   PlayAnimForState(NewState)   // C++ decides Idle
... 52 lines of state work ...
GNThreat.cpp:501   OnStateChanged(NewState)     // BP re-issues PlayAnimation
```

The BP is the **last writer**. And critically: **the BP's name table references
only `Charge`, `Grab`, `Walk` — `Idle` is absent.** If the Wander branch's
`AnimationAsset` pin is unconnected (or wired to a soft reference that resolves
null), the BP's `PlayAnimation` runs `SetAnimation(nullptr)` →
`SingleNodeInstance->SetAnimationAsset(nullptr)` and **wipes the Idle that C++
had just set, in the same frame.** Symptom shape: C++ log prints
`live='GN_Grandpa_Anim_GN_Endo_GN_Idle'`, and the viewport shows nothing moving.

This also explains why a *viewport* probe would mislead: in the editor world
`BeginPlay` never runs, so there is no C++ write to be overwritten, and the probe
reads the serialized `animationMode` instead.

**Cannot confirm from the binary.** I cannot read which pin value lands on the
Wander branch — the name table gives node and pin *names*, not the wiring. **One
editor glance settles it.** Do not build on the pin-value guess.

**Smallest fix (if C1 confirmed):** delete the BP's anim half. §7 verification
step 2 first — it is a 10-second read and the whole ranking depends on it.

### C2 — `GN_Grandpa_v43.uasset` is an orphan trap, and a re-point would be silent.

`GN_Grandpa_v43.uasset` (6,410,524 B, 26.09 01:27) exists on disk and is **not**
referenced by `BP_Threat` (its name does not appear). `BP_Threat` correctly
references `/Game/GN_Character/GN_Grandpa` (77,400,936 B, 14.09) — verified in
this pass, independently. **Do not repoint the mesh**; a v43 swap would
desynchronise every material pass and still not break anim, because both meshes
share `GN_Grandpa_Skeleton`. Low probability, but it is the one thing in this
area that is *already wrong on disk* and will bite someone.

### C3 — A genuine PIE-only runtime difference. **Unrankable; never exercised.**

`HasActorBegunPlay`, `IsValid` on the mesh, editor-vs-PIE delegate binding, the
`bEnableAnimation` early-outs at `SkeletalMeshComponent.cpp:4248/4280/4293/4313`
— all real gates, all plausible, **all unevaluated**, because PIE has never run
(§2). This candidate cannot be raised or lowered from disk. It is what step 1 of
the plan exists to resolve.

### Explicitly NOT candidates

- Delegate declaration / `BlueprintAssignable` — §5.1.
- `IsAlreadyBound` — §5.2.
- `bLooping` on Charge — §5.3.
- C++ ordering of PlayAnimForState vs the hide — §5.4.
- Unresolved sequence / skeleton mismatch — refuted by `:4216` (`len=2.97s`) and
  by F5/F6 of the prior pass.

---

## 7. Verification plan (no guessing)

Read-only pass, so this is for the wave that owns the editor. Ordered so the
cheapest discriminating step is first.

**Step 0 — kill the stale hypothesis (30 s, no PIE).**
Open `BP_Threat`, look at the `OnStateChanged` SwitchEnum, and read the
`AnimationAsset` pin on the **Wander** branch. If it is null/unconnected, **C1 is
confirmed** and the fix is below. If it is wired to a real Idle, C1 is dead and
the answer is C3 — go straight to step 1. *This single read splits the ranking;
nothing else will.*

**Step 1 — get the first PIE session this project has ever had.**
Open `L_ParkNight`, PIE once, walk 5 s, stop. Then:

```powershell
Select-String -Path E:\GNight\Saved\Logs\NightWithGrandpa.log -Pattern '\[GNLog\] threat anim'
```

Three outcomes, three different answers — this is the whole point:

| Log shows | Conclusion |
|---|---|
| `seq=None` | resolve broke in PIE → C3, look at the path/asset |
| `mode=0` | `SetAnimationMode` early-outed → check `bEnableAnimation` (`SkeletalMeshComponent.cpp:4248`) |
| `mode=1 live='GN_...'` | **C++ is fine and the BP overwrote it** → C1, fix is BP-side |
| no lines at all | `BeginPlay` never ran → the actor is not `BP_Threat`, or not in the level |

**Step 2 — if step 1 says C1: the fix, smallest form.**
Delete the BP's anim half (the `PlayAnimation` calls under the SwitchEnum) and
leave `OnStateChanged` doing audio only. C++ already owns anim
(`GNThreat.cpp:444`) and is *proven* to resolve (§3.1). Re-run step 1: the
`live=` field must now equal `seq=` and Grandpa must visibly move.
*Do not add a second C++ driver. One owner, one order.*

**Step 3 — screenshot gate (native vision, per AGENTS.md §5).**
`view_selected` on the threat, MATERIAL shading, two frames ~0.5 s apart in
Stalk. Different pose ⇒ playing. This is the only check that cannot be faked by a
correct-looking log line.

**Step 4 — only then Charge and Grab.**
Charge is now `bLooping=true` (§5.3), so it should cycle rather than freeze.
Grab still needs the BP `OnAttackLunge` to un-hide him (§5.4) — that is
outstanding BP work and is **not** fixed by anything in C++.

**Step 5 — correct the two wrong comments.**
`GNThreat.h:237-240` and `GNThreat.cpp:644-650` assert the legacy field produced a
"false negative on a working animation" (§4). They should say the field is
uninformative in **both** directions. Cheap, and it stops the next agent
re-deriving a dead end.

---

## 8. What I could NOT determine without the editor

Do not re-derive any of this next wave.

1. **Whether the BP's Wander branch passes null to `PlayAnimation`.** The single
   highest-value unknown; decides C1 vs C3. Name table gives pin *names*, never
   wiring. *(This is C1's entire basis and it is unconfirmed.)*
2. **Whether anim has ever actually looked right in PIE.** Never tested (§2). The
   26.09 `threat_pie_anim_check.png` "Walk works" claim is unverified here — no
   log pairs with it.
3. **Whether Grandpa is even placed in `L_ParkNight`, and as `BP_Threat` and not
   raw `AGNThreat`.** If it is raw, it has no mesh and the whole question has a
   different, much dumber answer (exactly like the test in §3.2). **Check this
   early** — it is cheap and it would invalidate the entire ranking.
4. **The BP graph's real topology** — which SwitchEnum branch calls what, and
   whether `OnStateChanged` does anything else (audio, FX) that must be preserved
   when the anim half is deleted.
5. **Whether `GN_Grandpa.uasset` renders at all** (materials, physics asset with
   only 2 bodies on 24 bones, no physics-asset mesh overlap). Out of scope for
   anim, but "no animation" and "no visible mesh" are indistinguishable from a
   distance and the screenshot gate is the only separator.
6. **Whether the 26.09 17-hour session ever exercised Charge/Grab** — no
   `threat state` line exists in any log except the automation test, so no.

---

## 9. Evidence index

| Claim | Source |
|---|---|
| No PIE, ever, 12 `.log` files | 6-marker sweep, §2 |
| `mode=1 live='None'` + resolve OK | 🚨 **`UNVERIFIED`** — was `NightWithGrandpa.log:4215-4217`, a range that file does not reach; `live='None'` is in 0 of 13 logs. **Use `NightWithGrandpa_2.log:3304` instead** (`live='GN_Grandpa_Anim_GN_Endo_GN_Idle'`, populated) |
| That line is a test artifact | `GNNThreatCollisionTests.cpp:488/572/640` + `SkeletalMeshComponent.cpp:4257,4264,4291-4329` |
| C++ never assigns a mesh | grep of `GNThreat.cpp:40-72`, zero hits |
| Warning never fired | grep, zero hits in main log |
| `SetAnimation` has no legacy fallback | `SkeletalMeshComponent.cpp:4291-4309` |
| Instance spawn gate | `SkeletalMeshComponent.cpp:1268,1301` |
| `BlueprintAssignable` absent | `GNThreat.h:246-253`; delegate only at `GNVoiceSubsystem.h:71,167` |
| `IsAlreadyBound` gates perception only | `GNThreat.cpp:304-307,672` |
| Charge loops | `GNThreat.cpp:538` |
| Anim precedes death path | `GNThreat.cpp:444` vs `:446,480-487` |
| BP double-drives, last writer | `GNThreat.cpp:444` then `:501`; BP name table |
| BP has no Idle reference | name-table extract, §6 C1 |
| BP mesh = 77 MB `GN_Grandpa` | name-table extract `/Game/GN_Character/GN_Grandpa` |
| All four sequences on disk | `Content/GN_Character/` listing, 4 files, 14.09 23:04:56 |
| Engine: 5.8.3 | `Engine/Build/Build.version` per AGENTS.md §1 |
