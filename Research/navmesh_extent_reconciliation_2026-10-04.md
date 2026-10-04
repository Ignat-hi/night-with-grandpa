# Navmesh extent reconciliation — is the factory's `NavMeshBoundsVolume` full-extent or half-extent?

**Date:** 2026-10-04 · **Lane:** READ-ONLY FORENSIC · **Builds/tests/editor run:** none
**Question:** does the factory's `NavMeshBoundsVolume` cover a proposed second-floor deck at
`z = 520 cm`, and can the antagonist reach it?

## VERDICT

| | |
|---|---|
| The literals `6200 / 6200 / 1000` are | **HALF-EXTENTS.** Lane A **CONFIRMED**, Lane B **REFUTED**. |
| Live world span of the factory volume | **`x −6200…+6200`, `y −6200…+6200`, `z −900…+1100`** |
| Lane B's `z −400…+600` | **REFUTED.** It requires the engine to halve a number it never halves. |
| Deck at `z = 520` inside the volume? | **YES**, with **580 cm** to spare at `+Z` (not "barely clears") |
| Deck headroom vs agent | **380 cm** available vs `AgentHeight=192` → **passes, 188 cm slack** |
| Can the antagonist reach it? | **NOT BY LADDER.** `bCanJump=False`, `bCanCrouch=False`, `AgentStepHeight=45` vs a **520 cm** floor-to-floor. Separate navmesh island unless a walkable route up is authored. |
| Was `fix_navmesh.py`'s `--apply` ever run? | **NO.** Scale is `(62,62,10)`, not the target's `(72,72,20)`. |

The span question is settled **from the engine**. Both lanes' arithmetic about the *script
constant* was inferential; the multiplication happens in `UBrushComponent::CalcBounds`, and
nothing in the chain doubles or halves anything.

---

## 1. THE ENGINE — how a `NavMeshBoundsVolume`'s extent is actually computed

The volume class itself computes nothing. It only registers:

`Runtime/NavigationSystem/Private/NavMesh/NavMeshBoundsVolume.cpp:124`
```cpp
NavSys->OnNavigationBoundsAdded(this);
```
`…/NavMeshBoundsVolume.cpp:39` — `GetBrushComponent()->Mobility = EComponentMobility::Static;`

The consumer is the navigation system, and **it takes the world AABB of the actor's
components** — not a brush property, not a `BoxExtent`:

`Runtime/NavigationSystem/Private/NavigationSystem.cpp:4145`
```cpp
UpdateRequest.NavBounds.AreaBox = NavVolume->GetComponentsBoundingBox(true);
```
(the same call recurs at `NavigationSystem.cpp:4172`, `:4191`, `:4413` for the
added / updated / gather-bounds paths.)

`Runtime/Engine/Private/Actor.cpp:2265` → `FBox AActor::GetComponentsBoundingBox(bool bNonColliding, bool bIncludeFromChildActors) const`
`Runtime/Engine/Private/Actor.cpp:2274`
```cpp
Box += InPrimComp->Bounds.GetBox();
```
`Runtime/Engine/Private/Actor.cpp:2272` — `bNonColliding` is `true` here, so every registered
primitive counts regardless of collision state.

`Bounds` is the cached component world bound, refreshed at:

`Runtime/Engine/Private/Components/SceneComponent.cpp:1708`
```cpp
Bounds = CalcBounds(GetComponentTransform());
```

And the brush's own contribution is **its model polygon vertices, transformed** — note that
`UModel::Bounds` and any `BoxExtent` are **not** in this chain at all:

`Runtime/Engine/Private/Components/BrushComponent.cpp:459`
```cpp
FBoxSphereBounds UBrushComponent::CalcBounds(const FTransform& LocalToWorld) const
```
`Runtime/Engine/Private/Components/BrushComponent.cpp:462-472`
```cpp
if(Brush && Brush->Polys && Brush->Polys->Element.Num())
{
    TArray<FVector> Points;
    for( int32 i=0; i<Brush->Polys->Element.Num(); i++ )
    {
        for( int32 j=0; j<Brush->Polys->Element[i].Vertices.Num(); j++ )
        {
            Points.Add((FVector)Brush->Polys->Element[i].Vertices[j]);
        }
    }
    return FBoxSphereBounds( Points.GetData(), Points.Num() ).TransformBy(LocalToWorld);
}
```
(`Runtime/Engine/Classes/Components/BrushComponent.h:26` — `TObjectPtr<class UModel> Brush;`)

### What this settles

> **World half-extent = local model half-extent × actor scale.** The engine multiplies by
> scale exactly once, in `TransformBy(LocalToWorld)`. **There is no doubling and no halving
> anywhere.** A `NavMeshBoundsVolume` has no `BoxExtent` property that participates.

Corroborated by the engine's own reporting API, which the script uses as its measuring
instrument — `BoxExtent` here is unambiguously a half-extent:

`Runtime/Engine/Private/Actor.cpp:5396-5401`
```cpp
void AActor::GetActorBounds(bool bOnlyCollidingComponents, FVector& Origin, FVector& BoxExtent, bool bIncludeFromChildActors) const
{
	const FBox Bounds = GetComponentsBoundingBox(!bOnlyCollidingComponents, bIncludeFromChildActors);

	// To keep consistency with the other GetBounds functions, transform our result into an origin / extent formatting
	Bounds.GetCenterAndExtents(Origin, BoxExtent);
}
```
(`Runtime/Engine/Classes/GameFramework/Actor.h:1611` — the declaration.)

⛔ **Lane B's premise is therefore structurally impossible.** It required either a
`BoxExtent` write that the script never performs (§2) or an engine halving that
`CalcBounds` does not contain.

---

## 2. WHAT `fix_navmesh.py` ACTUALLY WROTE

File: `E:\GNight\_staging\build\fix_navmesh.py`, **3790 lines**
(`[System.IO.File]::ReadAllLines(...).Count`), mtime `29.09.2026 10:25:44`.

**It writes the ACTOR'S SCALE. It never writes a `BoxExtent`, a `UModel`, or brush bounds.**
A whole-file search for `BoxExtent|box_extent|BuildSimpleBrush|UModel|brush` returns only
comments, the `BRUSH_CUBE_HALF_CM` constant, and `measure_volume` — **no write path**.

`_staging/build/fix_navmesh.py:2444-2448` (inside `apply_volume_transform`)
```python
    scale = (half[0] / BRUSH_CUBE_HALF_CM, half[1] / BRUSH_CUBE_HALF_CM,
             half[2] / BRUSH_CUBE_HALF_CM)
    xf = Transform(Vector(loc[0], loc[1], loc[2]), Rotator(0.0, 0.0, 0.0),
                   Vector(scale[0], scale[1], scale[2]))
    ok = vol.set_actor_transform(xf, False, False)
```
`_staging/build/fix_navmesh.py:876`
```python
BRUSH_CUBE_HALF_CM = 100.0
```
`_staging/build/fix_navmesh.py:871-872` (the script's own statement of the premise)
```python
# The NavMeshBoundsVolume brush is a 200 cm cube in LOCAL space -- half-extent
# 100 cm -- per the audit: two UCubeBuilder exports of 13 B each per level whose
```

### The three constants in dispute, read in place

`_staging/build/fix_navmesh.py:918`
```python
        "volume_now": ((0.0, 0.0, 100.0), (6200.0, 6200.0, 1000.0)),
```
`_staging/build/fix_navmesh.py:919`
```python
        "geom": ((-6143.70, -6916.00, -200.00), (6916.00, 6030.00, 2700.00)),
```
`_staging/build/fix_navmesh.py:921`
```python
        "deficits": {"x+": 716.00, "x-": 0.0, "y+": 0.0, "y-": 716.00, "z+": 1600.00, "z-": 0.0},
```

⛔ **Line 918 is NOT a write. It is a BASELINE — an EXPECTED value.** The lane briefs both
read it as the operative value. The script says so twenty lines above it:

`_staging/build/fix_navmesh.py:891-896`
```python
# THE 2026-09-29 BASELINE, AS DATA.  Research/nav_bounds_coverage_2026-09-29.md
# sections 2, 3 and 7.2.  This is the EXPECTED result, not the input: the script
# measures the level again and checks itself against this.
#
#   volume_now  = (location, half_extent) of the NavMeshBoundsVolume today.
#                 half_extent is 100 x actor scale, the audit's derivation.
```
`_staging/build/fix_navmesh.py:899` — and it states the span in the script's own words:
```python
#                 showed is not contaminated by the nav volume -- Park's Z reaches
#                 only -16.16..560 while the volume reaches -900..1101).
```
⛔ **The script labels the tuple `half_extent` at `:896` and derives `−900…1101` at `:899`.
Lane B's reading contradicts the file it was reasoning about; Lane A's agrees with it.**
(`1101` vs `1100` is the baseline's rounding; the arithmetic below gives exactly `1100`.)

Also relevant: the script **re-derives** the brush half-extent at run time rather than
trusting the constant — `_staging/build/fix_navmesh.py:2093`
```python
        brush_half = half[0] / vscale.x
```
and `_staging/build/fix_navmesh.py:2094-2099` warns if it is not 100 cm. The division in
`:2093` only makes sense if `half` and `vscale` are the same quantity's two halves — i.e.
`half = 100 × scale`. That is the engine relation of §1, in the script's own arithmetic.

### Deriving the span (not accepting either lane's)

Half-extent reading, `location (0,0,100)` ± `(6200, 6200, 1000)`:

```
x  [ 0 − 6200 , 0 + 6200 ] = [ −6200 , +6200 ]
y  [ 0 − 6200 , 0 + 6200 ] = [ −6200 , +6200 ]
z  [ 100 − 1000 , 100 + 1000 ] = [ −900 , +1100 ]
```

Full-extent reading would halve first: `x [−3100, +3100]`, `z [−400, +600]`.

### ⛔ Verifying `:921` — what its three numbers actually are, and what they measure

`:921` holds **six** per-axis shortfalls, not three. Lane A cited two of them as a
coincidence-fitting proof; that was unnecessary and the brief was right to insist on
re-derivation. What they measure: **how far the level's `geom` AABB (`:919`) pokes OUT of
the volume box** — positive meaning "pokes out", per `:901`
(`# deficits = the per-axis shortfall it reports, in cm, + meaning "pokes out".`).

All six, recomputed from `:918` + `:919` as half-extents:

| axis | volume face | geom face | shortfall | `:921` says | |
|---|---|---|---|---|---|
| `x−` | −6200 | −6143.70 | contained → 0 | `0.0` | ✅ |
| `x+` | +6200 | +6916.00 | **716** | `716.00` | ✅ |
| `y−` | −6200 | −6916.00 | **716** | `716.00` | ✅ |
| `y+` | +6200 | +6030.00 | contained → 0 | `0.0` | ✅ |
| `z−` | −900 | −200.00 | contained → 0 | `0.0` | ✅ |
| `z+` | +1100 | +2700.00 | **1600** | `1600.00` | ✅ |

**All six reproduce exactly.** Verified in-session, not inherited.

The same two faces under the full-extent reading:

| axis | full-extent face | would give | `:921` says | |
|---|---|---|---|---|
| `x+` | +3100 | **3816** | `716` | ❌ |
| `z+` | +600 | **2100** | `1600` | ❌ |

⛔ **Lane A's "suggestive coincidence" was under-argued, not wrong** — but the correct
argument is six-for-six, not two-for-two, and the full-extent reading is falsified rather
than merely disfavoured. The script's own comment at `:924` corroborates:
`"audit 3: NO, clipped.  716 cm at +X, 716 cm at -Y, 1600 cm at +Z."`

---

## 3. THE MAP — measured, with the instrument proved on controls first

`E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap`, **445 803 B**,
mtime `01.10.2026 5:32:48`.

### 3.1 Proving the instrument

The brief warned that a prior lane's probe returned "222/222 finite doubles" at sixteen
offsets because zero-filled neighbourhoods decode as `0.0`. **I did not use a
decode-and-check-finite probe.** I used three checks that cannot be satisfied by a
zero-filled neighbourhood:

1. **A uniquely-anchored structure.** The name map begins with `05 00 00 00 "None" 00`
   (UE writes `strlen + 1`). That byte pattern occurs **exactly once in the file, at
   offset 3989** — unambiguous.
2. **Self-validating entry layout.** Entry = `int32 len` + `len` bytes + 4-byte hash. Five
   consecutive entries parse with every length matching its char count:
   `9 → "Priority\0"`, `5 → "Quat\0"`, `14 → "RecastNavMesh\0"`,
   `17 → "RelativeLocation\0"`, `17 → "RelativeRotation\0"`, `16 → "RelativeScale3D\0"`.
   Walking from index 0 yields **269 entries cleanly**, giving
   **`RelativeLocation` = 17, `RelativeRotation` = 18, `RelativeScale3D` = 19.**
3. **Contiguous 8-byte-spaced nonzero triples.** A `(62, 62, 10)` cannot arise from zeros.

### 3.2 The controls (proved BEFORE the reading)

- `PS_Ignat` → `(−5600, 5600, 96)` expected at `fix_navmesh.py:923`
  (`"threat": (-5600.0, 5600.0, 96.0),` — read in place, not inherited).
  **Found at offsets 273767 / 273775 / 273783 — contiguous, exactly 8 bytes apart.**
  ✅ **CONTROL PASSES.**
- `RelativeScale3D` at offset `+73` from the location (brief's stated relation).
  Observed gap: `273430 − 273358 = 72` bytes. ⛔ **the brief's `+73` is off by one** — the
  measured relation is **+72**. The brief's own instruction ("never inherit a line number
  from a brief") applies to offsets too.

### 3.3 The readings

| value | occurrences in file | offsets |
|---|---|---|
| **`62.0`** | **2** | **273430, 273438** ← 8 apart |
| **`10.0`** | 3 | **273446**, 443099, 443367 |
| `(0, 0, 100)` triple (24-byte pattern) | 5 | **273358**, 277392, 280455, 283852, 286915 |
| `(−5600, 5600, 96)` triple | 1 | 273767 / 273775 / 273783 |
| **`6200.0`** | **0** | — |
| **`7200.0`** | **0** | — |
| **`72.0`** | **0** | — |
| **`20.0`** | **0** | — |

**Reading:** `RelativeLocation = (0, 0, 100)` at 273358 and
**`RelativeScale3D = (62, 62, 10)` at 273430** — a contiguous `FVector3d`, and exactly one
`(62, 62, ·)` vector exists in the whole map. This reproduces the brief's stated resolution
and, independently, Lane A's Control A
(`Research/factory_second_floor_2026-10-04.md:72`).

### 3.4 ⛌ Two zeros that carry real information

`6200.0` and `7200.0` are **absent from the file entirely**. That is not a probe failure —
the same probe finds `62.0` and `10.0` — it is the expected result, because **the half-extent
is never stored**. The map holds `location` + `scale`; the engine does the `× 100` at
`BrushComponent.cpp:472`. It also independently confirms §1: there is no `BoxExtent` field
holding 6200, so Lane B's arithmetic has nothing to operate on.

`72.0` and `20.0` are also absent. `fix_navmesh.py:920` gives the target as
`((0.0, 0.0, 900.0), (7200.0, 7200.0, 2000.0))`, which `:2444` would turn into scale
`(72, 72, 20)`. **Those values are absent → `apply_volume_transform` never ran, or its
result was never saved.** The live volume is still the 6200 baseline.

### 3.5 Honesty about attribution

The **values** `(0,0,100)` and `(62,62,10)` are measured, control-verified, and unique in
the file. That offset 273430 is specifically **`NavMeshBounds_Factory`** is **not**
engine-parsed by me — I did not complete the export-map walk. It rests on: uniqueness of
`(62,62,·)` in a map with one nav volume; the brief's independent report; and Lane A's
ordinal pairing landing on the same values. Marked **CORROBORATED, not export-parsed.**

---

## 4. THE ANSWER — coverage and reachability of the `z = 520` deck

### 4.1 Coverage: YES

Deck walking surface `z = 520`, plate `512–520`, beam soffit `430`. Volume `z [−900, +1100]`.

- **580 cm** of margin at `+Z` to the deck top (`1100 − 520`).
- **670 cm** of margin to the beam soffit (`1100 − 430`).

⛔ **Correction to Lane A's prose.** `Research/factory_second_floor_2026-10-04.md:469`
says *"inside, with 640 cm to spare"* — `640` matches neither `1100 − 520 = 580` nor
`1100 − 430 = 670`, and the brief's paraphrase ("580 cm") is the correct arithmetic. The
conclusion (inside) is unaffected; the number is a slip and should not be inherited.

### 4.2 ⛔ Agent values — re-derived, not inherited

`E:\GNight\Config\DefaultEngine.ini`, **898 lines** (`ReadAllLines().Count`).

| line | text |
|---|---|
| `:800` | `[/Script/NavigationSystem.RecastNavMesh]` |
| `:801-802` | `AgentRadius=44.000000` / `AgentHeight=192.000000` |
| `:848` | `bForceRebuildOnLoad=True` |
| `:850` | `[/Script/NavigationSystem.NavigationSystemV1]` |
| `:895` | `!SupportedAgents=ClearArray` |
| `:896` | `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=192.000000,AgentStepHeight=45.000000,… bCanCrouch=False,bCanJump=False,bCanWalk=True,…)` |

**Agent: radius 44 cm, height 192 cm, step height 45 cm, cannot crouch, cannot jump.**

The brief's pointers (`:896`, `:850`, `:895`, 898 lines) are **all correct**, and its warning
that AGENTS.md §2.4's pointers are stale is **also correct** — AGENTS.md cites `:816`/`:861`/
`:862`/`:814`/`:766`, none of which is any of the above.

### 4.3 ⛔ Headroom vs agent height — the check that decides it

The brief's warning is the right one and it nearly went the other way. **The governing
question is what is above the agent's feet, not what is below the deck.**

- Ceiling soffit `z = 900`; deck walking surface `z = 520`.
- **Headroom above the deck = 900 − 520 = 380 cm.**
- **380 cm > AgentHeight 192 cm → the deck is walkable. 188 cm slack.**

⚠️ The `430` figure that appears in Lane A's arithmetic is the **beam soffit**, and it is the
clearance for the **ground floor beneath the gallery** (`Research/factory_second_floor_2026-10-04.md:267`
— *"slab (z 0) to the beam soffit (z 430)"*). It is **not** the agent's headroom on the deck.
Lane A got this right too — `:210` *"=380.0 clear headroom above the deck / vs agent 192 cm
-> 188 cm slack"* — but a reader who grabbed only `430` would wrongly conclude the deck
bakes nothing. **It does not fail on headroom.**

### 4.4 ⛔ Coverage and headroom both pass — and the deck is still unreachable

Neither the volume span nor the headroom is the binding constraint. **The climb is.**

`fix_navmesh.py`'s own agent record: `bCanJump=False`, `bCanCrouch=False`,
`AgentStepHeight=45`. Floor-to-floor is **520 cm**. `AGENTS.md` §2.4's note that the tower
already proves the consequence is the same here: **the agent cannot ascend a ladder.**

So, precisely:

- **Does the volume cover the deck?** **YES** — 580 cm of margin.
- **Does the deck bake navmesh?** **Yes, on headroom** — 380 cm vs 192 cm.
- **Can the antagonist reach it?** **NOT as authored.** Every route onto it is a ladder
  (`Ladder_1` (−5200, +2200), `Ladder_2` (−5200, −2200),
  `AAA_modular_fire_escape_00` (+5900, −3200)). A 520 cm ladder is not a navmesh
  connection. **The deck will be a separate navmesh island (`ISLANDS ≥ 2`) unless a walkable
  route up is authored.**

⛔ **So Lane A and Lane B reached the SAME practical verdict for opposite reasons.** Lane B
concluded "separate nav island and unreachable" — which is correct — but via a span of
`−400…+600` that does not exist and that it called "barely clears". Lane A got the span and
the headroom right and reached the same conclusion through the climb. **The span dispute was
never the thing that decided the outcome.** Lane A says so itself at `:568` (*"at 520 cm,
conditional on the climb verb"*) and `:585`.

### 4.5 The 1600 cm `z+` deficit is a real, separate finding

`fix_navmesh.py:921` `z+: 1600` — geometry reaches `z = 2700`, volume stops at `1100`. The
crane rail and duct run sit at `1400–1503` and are outside the volume, so they cannot affect
the deck. But it does mean the factory nav volume is **clipped** at `+Z`, and
`fix_navmesh.py:920`'s target `((0,0,900),(7200,7200,2000))` → `z [−1100, +2900]` was
**never applied** (§3.4). Whether the deck needs the taller volume is a separate question —
at `z = 520` it does not.

---

## 5. LANE VERDICTS

### Lane A — `Research/factory_second_floor_2026-10-04.md`

| Claim | Verdict |
|---|---|
| The literals are **half-extents**; span `z −900…+1100` | ✅ **CONFIRMED** — by `BrushComponent.cpp:472` + `SceneComponent.cpp:1708` + `fix_navmesh.py:2444`, and by all six of `:921` |
| Deck at 520 is inside the volume | ✅ **CONFIRMED** — 580 cm margin |
| Headroom 380 vs agent 192 | ✅ **CONFIRMED** — `:896` re-derived |
| Deck unreachable without a climb verb | ✅ **CONFIRMED** — `bCanJump=False` at `:896` |
| *"with 640 cm to spare"* (`:469`) | ❌ **arithmetically wrong** — 580 (deck top) / 670 (soffit). Conclusion unaffected |
| Proof rested on two of six deficit identities | ⚠️ **under-argued, not wrong** — six-for-six holds; full-extent is falsified, not just disfavoured |

Lane A's byte-probe instrument is also **independently corroborated**: its Control A
(`NavMeshBounds_Factory` → `(0,0,100)`, scale `(62,62,10)`) reproduces my own control-passed
measurement at 273430, and its Control B (`PS_Ignat` → `(−5600, 5600, 96)`) reproduces my
offset-273767 triple.

### Lane B — this session's orchestrator brief

| Claim | Verdict |
|---|---|
| `6200/6200/1000` are **full extents** | ❌ **REFUTED** |
| Span `z −400…+600`, *"barely clears"* | ❌ **REFUTED** — the span is `−900…+1100`; margin is **580 cm**, not marginal |
| Win location is a separate nav island / unreachable | ✅ **conclusion happens to be right** — but for the **climb**, not the bounds |

**Which arithmetic was wrong, and why.** Lane B halved the tuple and Lane A did not. The
tuple is a half-extent because (a) `AActor::GetActorBounds` returns it via
`Bounds.GetCenterAndExtents` (`Actor.cpp:5400`), so the measuring instrument reports
half-extents; (b) `UBrushComponent::CalcBounds` multiplies the model's local `±100` vertices
by the actor transform exactly once (`BrushComponent.cpp:472`), so scale `10` yields `±1000`;
and (c) all six of `:921` reproduce to the centimetre as half-extents and **none** does as
full extents. Lane B did not consult the engine and did not test its hypothesis against
`:921` — a two-second check that falsifies it.

⛔ **A shared premise worth flagging: both lanes read `fix_navmesh.py:918` as the operative
value. It is a BASELINE — an expected value the script checks itself against
(`:891-893`).** The live value had to come from the map, and it does (§3), which is how the
un-applied target came to light at all.

---

## 6. OPEN / UNVERIFIED

- **`UNVERIFIED` — the deck and ceiling geometry itself.** `z = 900` ceiling (13 ×
  `SM_Ceiling_*`), `430` beam soffit, `520` deck top and the ladder head positions are all
  **Lane A's measurements, not independently re-derived here** — verifying them needs the
  editor, which this lane may not open. The *arithmetic on top of them* is mine and checks
  out.
- **`UNVERIFIED` — export-map attribution.** Offset 273430 is not engine-parsed as
  `NavMeshBounds_Factory`; see §3.5.
- **`UNVERIFIED` — whether the deck bakes in practice.** Coverage and headroom both pass on
  paper. Only a bake with an explicit `query_extent` (≥ `(50,50,250)`, sampled **on the
  deck**, not the floor — AGENTS.md §3 trap 6) can prove it.
- **`UNVERIFIED` — the climb.** Lane A records that ladder mesh heights were never measured
  (`:626-627`), so "a 520 cm ladder is not a navmesh connection" rests on the agent
  descriptor, not on a measured ladder top. The agent side is solid (`bCanJump=False`,
  `AgentStepHeight=45` vs 520 cm floor-to-floor — a 11.6× step).
- **The `z+` clip at 1600 cm** is a genuine open item on the factory volume, independent of
  the deck.