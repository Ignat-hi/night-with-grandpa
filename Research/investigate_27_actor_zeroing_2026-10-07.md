# The 27 factory actors: the incident evidence, the live mechanisms, and the disposition

**Lane:** read-only investigation, 2026-10-07. No build, no editor, no edits outside this file.
**Engine source read from:** `C:\Users\Ignat\UE5.8\UE_5.8` (`Engine/Build/Build.version`: 5.8.3, CL 58210709,
`++UE5+Release-5.8` — read this session, not inherited).
**Instruments:** `rg` is **not installed** on this machine, so every line count below is
`[System.IO.File]::ReadAllLines` + `[regex]::IsMatch`, counting **line hits**, never `.Matches.Count`
and never `Measure-Object -Line`. Every reported zero is preceded by a positive control **in this file**.

---

## 0. The one-paragraph answer

The "27 zeroed actors" claim **has no primary evidence behind it, and the sentence it grew out of
says the opposite thing.** Its earliest written form (`2857d31`, 2026-09-28 03:36) is marked
`UNVERIFIED` **at birth** and reads **"27 factory actors set to scale 1"** — scale **1**, which is this
project's own *correct* value for the factory. The word "zeroed" appeared **six hours later**
(`b010e56`, 09:23) together with the invented mechanism, and that mechanism **contradicts itself in the
same paragraph**. There is **no census of the 27 actors anywhere** — zero scale-zero hits across every
`*.log`/`*.txt`/`*.json` in `_staging` and `Saved/Logs`, against controls of 19 and 47 hits. The 09-27
log cannot exist to settle it, and structurally could not have recorded the call anyway.

**Disposition: UNEXPLAINED and unrecoverable from what survives.** But the investigation did find a
**live, engine-confirmed mechanism** whose failure signature matches the single surviving clue, and
whose absence of engine protection is itself measurable. That mechanism is `set_actor_scale3d()` called
with an omitted argument — **not** `set_actor_transform`. §6 gives it precisely and stops there,
without claiming it caused this incident.

---

## 1. The incident evidence — and it says "scale 1"

### 1.1 Birth of the number: `2857d31`, `BUILD_REPORT.md`, 2026-09-28 03:36 +0500

Commit `2857d31` *"Night with Grandpa: recovery baseline of authored state"* is the earliest commit in
this repository that contains the string `27 factory actors` at all
(`git log --all --reverse -S "27 factory actors" --name-only` → `2857d31 BUILD_REPORT.md`).
Its exact text, `git show 2857d31:BUILD_REPORT.md`, §0.13.2:

> ⚠️ **`UNVERIFIED` — the two actor counts and the two absolute sizes.** The session reported
> **27 factory actors set to scale 1** and **19 park actors set to scale 100**, and
> `E:\GNight\_staging\shots\park_scale100.png` exists as the before/after evidence. **I could not
> confirm the counts or the on-disk actor scales from a file**, and the current boot log contains
> no `set_actor_transform` or `set_properties` dispatch at all — every MCP call in
> `NightWithGrandpa.log` went through `ProgrammaticToolset.execute_tool_script`
> (`log:3196`, `:3214`, `:3255`, `:3289` … `:4214`), whose arguments are **not written to the log**.

Four facts, all load-bearing:

1. **The number was `UNVERIFIED` when it was written down**, by the very sentence that recorded it.
2. **The value is `scale 1`, not zero.** Not "zeroed", not "collapsed to 1/100th", not "reset".
3. **Scale 1 is the CORRECT value for the factory.** `docs/topic/levels-and-art.md:39` —
   *"Everything else - factory, tower, house, all `gap_props`, all imported Poly Haven and ambientCG
   meshes - is authored in CENTIMETRES at scale 1."* So as written, the sentence describes the
   project rule being **applied**, not violated.
4. **Unverifiability was structural, not an oversight.** MCP arguments are never logged, so this
   class of claim was unauditable *from the moment it was made*.

### 1.2 Corruption: `b010e56`, "Wave 1", 2026-09-28 09:23 — six hours later

`git log --all --reverse -S "27 factory actors" --name-only` shows `b010e56` adding the phrase to
`AGENTS.md`, `BUILD_REPORT.md`, `Research/DOCS_TRUTH_AUDIT.md`, `docs/topic/known-false-claims.md` and
`docs/topic/tooling-contracts.md` — i.e. the claim entered the whole documentation set at once.

`git show b010e56:AGENTS.md`:

> …call silently zeroed 27 factory actors. Always send the complete transform.

### 1.3 ⛔ The two sources disagree about **which field** was zeroed — and both cannot be true

`git show b010e56:docs/topic/tooling-contracts.md` §2.1, **unchanged verbatim through `0970ff9`**
(re-checked at `180aa7f`, `8b3597f`, `623ffab`, `c204719`, `8440b02`, `0970ff9`):

> The tool does not merge: a field you leave out is **not** "leave it alone", it is **"set it to
> identity"** — location (0,0,0), rotation 0, **scale 1**.
>
> **A scale-only call therefore silently zeroed 27 factory actors' locations and rotations.** The
> call returned success. Nothing in the log said otherwise.

| Source | Field claimed zeroed | Scale's identity value, by its own sentence |
|---|---|---|
| `AGENTS.md` | scale (implied) | — |
| `tooling-contracts.md` §2.1 | **locations and rotations** | **1** |

⛔ **The claim is internally impossible before any engine source is read.** By its own stated
mechanism, an omitted field becomes *identity*, and identity's scale is **1**. A "scale-only call"
therefore cannot zero scale — it would zero **location and rotation** to 0 and leave scale at whatever
was sent. The AGENTS.md phrasing dropped the field names and inverted the story; the
tooling-contracts phrasing kept them and is the one that matches its own mechanism.

⛔ **A third, incompatible explanation exists in the repo and was never reconciled.**
`_staging/build/art_pass_park_v2.py:172` and `:1867`:

> two lanes touching one actor list is how 27 factory actors got zeroed.

That sentence is in a **park** script explaining a **factory** incident, with no evidence attached. It
is a fourth-order restatement, not a competing hypothesis with a receipt.

### 1.4 ✅ What the *current* on-disk topic file still says — correctly

`docs/topic/levels-and-art.md:51`, read this session:

> ? **The actor counts could not be confirmed:** 27 factory at scale 1 and 19 park at scale 100.

⛔ Worth recording: the file that **survives** with the correct "at scale 1" wording is the one the
later corruption did not overwrite. Anyone auditing `levels-and-art.md` today gets the true version;
anyone auditing `AGENTS.md` gets the invented one.

### 1.5 The refutation that prompted this lane is **UNCOMMITTED**

`git status --short -- AGENTS.md docs/topic/tooling-contracts.md` → ` M AGENTS.md`.
`git log --oneline -S "27 factory actors zeroed" -- AGENTS.md` → **no commits**.
So the working tree (`AGENTS.md:419-427`, *"the '27 factory actors zeroed' incident is now
UNEXPLAINED, not explained"*) is ahead of `HEAD` (`43db66a`), and **`docs/topic/tooling-contracts.md`
still carries the self-contradicting "zeroed … locations and rotations" text with no retraction at all.**

---

## 2. ⛔ No census of the 27 actors exists, and no zero scale is recorded anywhere

### 2.1 Corpus-wide search for a zero scale, with controls

All `*.log`, `*.txt`, `*.json` under `_staging` and `Saved/Logs`, patterns
`scale[:=][([{]0\.0`, `scale3d[:=][([{]0\.0`, `"scale3d":[0.`, `"scale":[0.`, `(0.000, 0.000, 0.000)`:

```
CONTROL-A  'actor scale'    hits = 19    (>0 -> instrument proven)
CONTROL-B  'scale: (1.0'    hits = 47    (>0 -> instrument proven)
SCALE-ZERO hits             =  0
```

⛔ **A first attempt at this search returned 827 hits and was wrong.** It matched `loc=(0.0,0.0,0.0)`
and `vel=(0.0,0.0,0.0)` — the shape, not the field. A zero that comes from a loose pattern is worse
than no zero, because it manufactures a finding. The count of 0 above is from the scale-anchored
patterns only, and both controls fired.

`Research/CLAIMS_LEDGER.md` (1973 lines): `\b27\b` → **0** hits; control `'scale'` → **22** hits.

### 2.2 The project's only factory census **with per-actor scale** — and what it shows

`_staging/eo_full_factory.json`, 13 927 B, mtime **2026-09-07 18:26:59**, a 47-actor census of
`L_FactoryNight` carrying `X/Y/Z` **and `SX/SY/SZ`** per actor:

| Actors | Scale |
|---|---|
| 26 | `(1,1,1)` |
| 6 | `(4,2,3)` |
| 4 | `(1,1,2)` |
| 4 | `(2,2,20)` |
| 2 | `(1,60,20)` |
| 2 | `(60,1,20)` |
| 2 | `(8,2,6)` |
| 1 | `(60,60,1)` |
| **0** | **any zero** |

⛔ **And every one of the 26 at identity is an engine or utility actor**, enumerated:
`WorldSettings`, `Brush_0`, `PlayerStart_0`, `PointLight_0..3`, `DirectionalLight_0`, `SkyAtmosphere_0`,
`SkyLight_0`, `ExponentialHeightFog_0`, `PlayerStart_1`, `TargetPoint_1`, `PointLight_4..10`,
`DirectionalLight_1`, `BuoyancyManager_0`, `DefaultPhysicsVolume_0`,
`GameplayDebuggerPlayerManager_0`, `ChaosDebugDrawActor`, `AbstractNavData-Default`.

**Not one `StaticMeshActor`.** All **21** `StaticMeshActor_*` in this census sit at non-identity scale
(e.g. `StaticMeshActor_10` `S=(60,60,1)`, `_11` `S=(60,1,20)`, `_27` `S=(2,2,20)`).

⛔ **Honest limits of this artifact, stated so it cannot be over-read:**
- It is dated **2026-09-07**, **three weeks BEFORE** the incident was reported. It is not an
  "after" measurement and therefore neither confirms nor refutes the incident.
- It shows there was **no standing block of 27 mesh actors sitting at identity** in the factory.
- It is the nearest number on disk to the claim, and it is **26 engine actors at scale 1** — a
  coincidence of shape that this report explicitly declines to interpret as the incident.

`_staging/eo_factory_actors.json` — 27 bytes, entire contents: `Folder does not exist: ''`. **A failed
probe saved as a `.json` artifact.** Another instrument lesson for the same lane.

`_staging/eo_park_actors.json` — a bare `refPath` list, **no scale fields at all**. So the sibling
"19 park actors at scale 100" has no on-disk census either.

### 2.3 The one later measured factory scale, single-actor

`_staging/fac_real6.log:4098`, 2026-10-01, emitted by `art_pass_factory_v2.py`'s floor-probe block:

```
4093: [FACAAA-V2]      label       : SM_FactoryFloor
4096: [FACAAA-V2]      actor loc   : (0.0, 0.0, 0.0)
4097: [FACAAA-V2]      actor rot   : pitch=0.00 yaw=0.00 roll=-90.00
4098: [FACAAA-V2]      actor scale : (1.000, 1.000, 1.000)
```

One actor, scale 1, on 2026-10-01 — a month after the incident. **Not a census** and I do not use it
as one.

### 2.4 ⛔ The incident's log cannot exist, and could not have recorded the call

- Oldest `_staging/*.log`: **2026-09-25 21:28** (`_clone_streamline.log`).
- Oldest `Saved/Logs/*`: **2026-10-01 06:19**. `.gitignore` excludes `Saved/` except `Saved/shots/`.
- Files dated **2026-09-27**: **1204** (381 in `Saved\shots`, 353 in `_staging\shots`, 113 in
  `_staging\preview`, the rest ambientCG/PolyHaven downloads). The only `.md`/`.txt`/`.log` among
  them are shot-placement lists (`fac_*.txt`, `park_*.txt`) and build logs — **no census, no log**.

**The one incident-day artifact:** `Saved/shots/park_scale100.png.txt`, **2026-09-27 17:48**,
**769 608 bytes**, and its first bytes are `iVBORw0KGgo` — it is a **raw base64 PNG payload**, an
eyes-gate blob with no text verdict. Its PNG survives at `_staging/shots/park_scale100.png`,
**577 206 B, 2026-09-27 17:49**.

⛔ **It shows the PARK, and it is the artifact behind the *19 park actors at scale 100* claim — not
the factory, and not the 27.** The factory half of the origin sentence never had a picture.

---

## 3. Scale-only, or a full identity reset? — the surviving clue says **scale-only, toward 1**

This is the single question that discriminates hardest between candidates, so it is worth being exact
about what it does and does not settle.

| Signature | Consistent with the surviving sentence? |
|---|---|
| scale → **0**, location+rotation untouched | Yes, shape-wise — but **no evidence of the value 0 exists** |
| scale → **1**, location+rotation untouched | **Yes — and this is the only value ever written down** |
| location+rotation → 0 (scale untouched or 1) | Only `tooling-contracts.md`'s variant; contradicts `AGENTS.md` |
| full identity reset (loc 0, rot 0, scale 1) | No — no surviving sentence mentions location or rotation |

**Answer, at the confidence the evidence allows:** the one surviving datum describes a **scale-only
write with value 1**, i.e. an **actor-scale normalisation pass** — which is exactly the operation this
project's own rule §2.2.3 **requires** for the factory. ⛔ This is the best-supported reading of a
single unverified sentence, **not a measurement**. No census of those 27 actors exists, so "scale-only
vs. full reset" cannot be settled; what *can* be said is that **no surviving source claims a full
identity reset**, and **no surviving source claims the value 0**.

---

## 4. Candidate mechanisms — every live path in UE 5.8 Python that can set scale to (0,0,0)

All `file:line` read from `C:\Users\Ignat\UE5.8\UE_5.8` this session.

| # | Mechanism | Engine `file:line` | Can produce scale (0,0,0)? | 27 at once? | What would distinguish it |
|---|---|---|---|---|---|
| **1** | `ActorTools.set_actor_transform(actor, xform, worldspace=True)` | `Engine/Plugins/Experimental/Toolsets/EditorToolset/Content/Python/editor_toolset/toolsets/actor.py:122-123` (signature), `:145-152` (body) | **NO.** `xform` is a required positional — there is no omitted field to omit. Body: `root = actor.root_component` / `if root: root.modify()` / `actor.set_actor_transform(xform, False, True)` | n/a | — **REFUTED as the named cause** |
| **2** | `unreal.Transform()` with defaults, written back | `NoExportTypes.h:2116` (`HasNativeMake`, **no** `HasNoOpConstructor`, unlike `:2096`); `KismetMathLibrary.h:3932` `MakeTransform(..., FVector Scale = FVector(1,1,1))`; `PyWrapperStruct.cpp:476` → `PyGenUtil.cpp:1060-1068` | **NO — the default scale is `(1,1,1)`.** `ApplyParamDefaults` writes it because `ParamDefaultValue.IsSet()` | n/a | — **REFUTED** |
| **3** | `unreal.Transform(scale3d=Vector(0,0,0))` | `_staging/transform_api_probe.json`: `"kw_rotation_scale": "FAIL call() 'scale3d' is an invalid keyword argument for this function"` | **NO — raises `TypeError`.** The struct field is `scale3d` but the native-make parameter is `scale`; keywords do not bind | n/a | — **REFUTED** |
| **4** | `ActorTools.get_actor_transform` returning `unreal.Transform()` | `actor.py:117` — `return root.get_relative_transform() if root else unreal.Transform()` | **NO zero** — but a read-modify-write loop would write scale **1** over the real value. A genuine silent clobber, just not a zeroing | YES | would show scale **1**, never 0 |
| **5** | `unreal.Actor.scale` property | `Engine/Source/Runtime/Engine/Classes/GameFramework/Actor.h` — **0** `UPROPERTY` matching `*scale*` across all 5077 lines | **THE PROPERTY DOES NOT EXIST** on `AActor`. Scale lives on `USceneComponent` as `RelativeScale3D` | n/a | — **REFUTED** |
| **6** | ⭐ **`actor.set_actor_scale3d()` called with NO argument** | `Actor.h:1706` — `ENGINE_API void SetActorScale3D(FVector NewScale3D);` **no C++ default**; `PyGenUtil.cpp:1064` — writes a default **only** `if (ParamDef.ParamDefaultValue.IsSet())`; `PyUtil.h:313-316` — `FFunctionStackOnScope` ctor calls `PropIt->InitializeValue_InContainer(StackMemory)`; `Vector.h:150` — `/** Default constructor (no initialization). */ [[nodiscard]] TVector() = default;`; `PyGenUtil.cpp:1081-1085` — too many args is the **only** arity error, so too few is legal | **YES — this is the live one.** Omitting the argument is permitted; the slot keeps the struct's default-constructed value, which `Vector.h:150` documents as **uninitialised**. On a fresh `alloca` frame that is zeros in practice, **but the value is not specified to be zero** — I decline to call it guaranteed | **YES**, in a loop | **scale (0,0,0) with location and rotation untouched** — the only candidate matching §3's scale-only shape |
| **7** | Component-level scale write | `SceneComponent.cpp:1865-1875` `USceneComponent::SetRelativeScale3D`; property `relative_scale3d` / `set_relative_scale3d`, confirmed present in `_staging/build/eyes_api_surface_result.json` | **YES.** Note `Actor.cpp:5087-5091` — `GetActorScale3D()` returns `RootComponent->GetComponentScale()`, so for a `StaticMeshActor` the actor scale **is** the component scale; a component-only census and an actor-level census agree here | YES | visible to `get_actor_scale3d()` for mesh actors; invisible for actors whose root is *not* the mesh |
| **8** | ⭐ **Zero-scale PARENT cascade** | `SceneComponent.cpp:1987-1993` — `if (GetAttachParent() != nullptr && !IsUsingAbsoluteScale()) { … NewRelScale = NewScale * ParentToWorld.GetSafeScaleReciprocal(ParentToWorld.GetScale3D()); }`; `TransformVectorized.h:1966-1976` and `TransformNonVectorized.h:1600-1610` — `if (FMath::Abs(InScale.X) <= Tolerance) SafeReciprocalScale.X = 0.f;` | **YES — and it is the only silent one.** Writing scale **1.0** to a child of a zero-scale parent writes **0**, because the safe reciprocal of 0 is 0 | **YES — every child of one parent, at once** | scale (0,0,0) across a whole subtree **while the caller passed 1.0** |
| **9** | `UEditorActorSubsystem.SetActorTransform` — the **6-arg** one | `EditorActorSubsystem.h:366` — `bool SetActorTransform(AActor*, const FTransform&)`; impl `EditorActorSubsystem.cpp:2686-2698` | **NO** — a single `const FTransform&`, so identical to #2 | n/a | ⛔ **Two different functions share this name.** `_staging/home_actors.py:160` calls the 6-arg form `eas.set_actor_transform(a, loc, rot, scale, False, False)`; the refuted rule cited the 3-arg toolset form. Any future audit must say **which** |
| **10** | Engine-side "reset to default" | `SceneComponent.cpp:1869-1873` — the guard is `if (NewScale3D.ContainsNaN()) { …warn…; NewScale3D = FVector(1.f); }`; `Actor.cpp:5160-5165` — `SetActorTransform` guards only `!NewTransform.ContainsNaN()`; `Actor.cpp:5078-5084` — `SetActorScale3D` has **no guard at all** | ⛔ **There is no zero-scale protection anywhere on this path. The only reset is NaN → 1.0, and zero is not NaN** — so every candidate above is unopposed by the engine | — | — |

**Two structural notes that outlive this incident:**

- **The engine never refuses zero scale.** `Actor.cpp:5078-5084` forwards it straight to the root
  component; `SceneComponent.cpp:1865-1875` only rescues NaN. A zeroed actor is a *valid* state that
  the engine accepts and serialises without complaint.
- **`AActor::GetActorScale3D()` cannot observe a rootless zero** — `Actor.cpp:5089-5093` returns
  `FVector(1,1,1)` when `RootComponent` is null. So a `get_actor_scale3d()` census can never *see* a
  zero scale on such an actor. That is a blind spot in the very instrument the origin sentence
  prescribed (`BUILD_REPORT.md` §0.13.2's `Counter(tuple(round(v,3) for v in x.get_actor_scale3d()))`).

---

## 5. Why the standing rule must not simply be deleted — and what is actually true of it

The brief's instruction is right, and the mechanism table sharpens it:

- ⛔ **Wrong:** the rule named `set_actor_transform`, an omitted *field*, an omitted *scale*, and
  **27** actors. All four of those are unsupported by anything on disk, and #1/#2/#3 are
  engine-**refuted** individually.
- ✅ **True and load-bearing, but about a different function:** an **omitted argument** to a
  Python-callable UFUNCTION is not a no-op — it is the parameter's **default-constructed value**
  (`PyGenUtil.cpp:1060-1068` + `PyUtil.h:313-316`). For `SetActorScale3D` that parameter has **no**
  C++ default (`Actor.h:1706`) and `FVector`'s default constructor is documented as
  *"no initialization"* (`Vector.h:150`). Candidate **#6** is that rule, correctly stated, and
  candidate **#8** is a second instance of the same blindness that no rule in the repo covers.
- ⛔ **`docs/topic/tooling-contracts.md` §2.1 has not been retracted at all** and still carries the
  self-contradicting sentence. It is the oldest live instance of the corruption and the most likely
  to be re-quoted by the next reader.

---

## 6. DISPOSITION

> ## **UNEXPLAINED — and unrecoverable from what survives.**
> **The register entry should read:** *27 actors, `L_FactoryNight`, scale-only. No census exists.
> The one value ever written down for them is scale 1, which is the project's own correct factory
> value. The number was `UNVERIFIED` at birth; the "zeroed" wording and its mechanism were added six
> hours later, in a commit where they contradict themselves. Cause: **UNKNOWN — do not supply one.***

**Why "unrecoverable", not merely "unproven":**

1. The number was `UNVERIFIED` in the sentence that first recorded it (`2857d31`), and says **scale 1**.
2. The zeroing wording and the mechanism entered together in `b010e56` and **contradict each other and
   their own definition of identity** (§1.3). There is no independent witness to arbitrate.
3. **No census of the 27 exists** — 0 scale-zero hits corpus-wide with controls of 19 and 47 (§2.1);
   the one factory census predates the report by three weeks (§2.2).
4. **The log is doubly unavailable** (§2.4): the 09-27 log has rotated away, and even if it had
   survived it would carry **no MCP arguments**, because every dispatch went through
   `ProgrammaticToolset.execute_tool_script`.

**Surviving clues — the complete set:**

| Clue | Value | Confidence |
|---|---|---|
| Actor count | **27** | reported, never measured |
| Level | **`L_FactoryNight`** | reported |
| Which fields | **scale only**; no surviving source names location or rotation | inferred from the single sentence |
| The value written | **scale 1** — the project's *correct* factory value | reported, never measured |
| Sibling claim | 19 park actors at scale 100 | reported, no census; its PNG is `_staging/shots/park_scale100.png` (2026-09-27 17:49) |
| Script / MCP call / diff | **none survives** | — |

### What I am explicitly **not** concluding

⛔ I am **not** nominating candidate #6 (`set_actor_scale3d()` with an omitted argument) or #8
(the zero-scale-parent cascade) as the cause. Both are real, engine-confirmed, unprotected by any
zero-guard, and #6 is the only candidate whose signature is scale-only — **and neither has a single
byte of evidence connecting it to this level on this date.** Naming one would be the exact failure this
lane was convened to prevent: replacing an invented cause with a plausible one, which is harder to
detect because it carries a `file:line`.

⛔ I am **not** accepting the repo's own alternative — *"two lanes touching one actor list is how
27 factory actors got zeroed"* (`_staging/build/art_pass_park_v2.py:172`, `:1867`) — as a cause. It
appears in a **park** script, explains a **factory** incident, has no evidence, and post-dates the
claim it would replace.

### Recommended register text (one line, honest)

> **UNEXPLAINED (2026-10-07).** 27 actors in `L_FactoryNight`, scale-only. No census survives; the
> number was `UNVERIFIED` at birth and read *scale 1*. The "zeroed" wording and its mechanism were
> added 6 h later in `b010e56` and are self-contradictory. `set_actor_transform` is **refuted** as the
> cause (`actor.py:122-123`; `KismetMathLibrary.h:3932`). **Do not delete the underlying rule** — the
> real, engine-confirmed form is *an omitted argument is not a no-op*: `SetActorScale3D(FVector
> NewScale3D)` has no C++ default (`Actor.h:1706`), `ApplyParamDefaults` writes only when a default
> exists (`PyGenUtil.cpp:1064`), and `FVector`'s default ctor is *"no initialization"*
> (`Vector.h:150`). The engine guards **NaN only**, never zero (`SceneComponent.cpp:1869-1873`).

---

## 7. Instrument notes for whoever reads this next

- `rg` is **not installed**; `Select-String -AllMatches` returns an empty `.Matches` on genuinely
  present strings. Every count here is `[System.IO.File]::ReadAllLines` + `[regex]::IsMatch` on lines.
- **A first zero-scale search returned 827 hits and was wrong** — it matched `loc=(0.0,0.0,0.0)` and
  `vel=(0.0,0.0,0.0)`. Anchor scale patterns to the field name. A loose zero is worse than no zero.
- `Saved/shots/*.png.txt` are **base64 PNG payloads**, not text verdicts (769 608 B for
  `park_scale100.png.txt`). Reading them as text returns an unreadable wall; check the first bytes for
  `iVBORw0KGgo`.
- `_staging/eo_factory_actors.json` is **27 bytes** and contains `Folder does not exist: ''` — a
  failed probe persisted as a `.json`. Its name invites trust it has not earned.
- **The refutation is uncommitted**: ` M AGENTS.md`, and
  `docs/topic/tooling-contracts.md` carries **no retraction whatsoever**.
- `git log --all --reverse -S "<string>" --name-only` is the instrument that dates a *claim* rather
  than a *fact*, and it is what separated "scale 1" from "zeroed" here. Six hours is the entire
  distance between the two versions.
