import io

# ---------- 1. the evidence note ----------
note = r'''# Park actor census — 2026-10-01

Settles three claims in `AGENTS.md` that the eyes-gate render had already put in
doubt. Measured, not inferred: `E:\GNight\_staging\park_census.json`, produced by
`_staging\park_census.py`.

## Method, and the two things that had to be fixed first

- ⛔ **`unreal.GameplayStatics.get_current_level_name()` requires a world context
  object in 5.8.** Calling it bare died with
  `TypeError: get_current_level_name() required argument 'world_context_object' (pos 1) not found`.
  The world is now fetched first and passed in.
- ⛔ **`les.load_level()` does not survive `-ExecutePythonScript`.** The first
  version loaded each level in turn; the editor exited cleanly 14 s in, right after
  the first load, with no traceback. The park needs no load — `EditorStartupMap`
  already opens it — so the load was dropped rather than worked around.

The map is asserted by name from **two independent sources** before anything is
counted, so a silent boot onto the wrong level cannot produce a confident wrong
census:

```
[CENSUS] map confirm: get_current_level_name='L_ParkNight'  editor_world='L_ParkNight'
```

Counts come from `EditorActorSubsystem.get_all_level_actors()` only.
**`find_actors` is used nowhere** — it filters on LABEL, not object name, which is
how this project once reported "PlayerStart count 0" for a level that has two.

## The census

**314 actors: 289 `StaticMeshActor`, 11 `PointLight`, 3 `AudioVolume`,
2 `PlayerStart`, 1 each `BP_Threat_C` / `DirectionalLight` /
`ExponentialHeightFog` / `NavMeshBoundsVolume`.**

**153 vegetation actors. Zero birch.**

| Mesh | Count |
|---|---|
| `SM_ParkShrub` | 34 |
| `SM_ParkTree_Decid` (Poly Haven island tree) | **15** |
| `SM_ParkTree_Broad` (Poly Haven quiver tree) | **14** |
| `SM_ParkFir` (fir saplings) | **14** |
| `SM_Park_ShrubB` / `_ShrubA` | 11 / 10 |
| `SM_ParkSpruce_Trunk` / `_Canopy` | 7 / 7 |
| `SM_Park_Weeds`, `_ShrubC`, `_GrassB` | 6 / 6 / 6 |
| `PH_dead_tree_trunk` | 4 |
| `SM_ParkTree_Broad2`, `SM_ParkPine_Canopy`, `SM_ParkPine_Trunk` | 3 / 3 / 3 |
| `SM_fern_02`, `_ShrubD`, `SM_grass_medium_01`, `SM_dry_branches_medium_01` | 3 / 3 / 2 / 2 |

**67 tree actors alone.** **11 `SM_Park_Lamp` actors** (and 11 `PointLight`s).

## What this refutes

### 1. `AGENTS.md` L537 — "Trees in the park | None"

**False.** 153 vegetation actors including 67 trees. The line is corrected.

### 2. The birch licence blocker is MOOT, not resolved

`AGENTS.md:356-357` records:

> Sketchfab returns `HTTP 401` anonymously; one free account would unblock the
> birches. **That decision is LO's, not an agent's.**

And the park row records *"Birch closed on existence and licence, blocked on
retrieval (`HTTP 401`)"*.

**There is no birch.** No asset named birch exists under `Content\`, and
`anything_named_birch` is empty in the census. So the 401 never gated anything —
the trees came from **Poly Haven** (`island_tree_02`, `quiver_tree_01_02`,
`fir_sapling_b/c`, `dead_tree_trunk`, `street_lamp_01`) and **ambientCG**
(`grass_bermuda_01`, `grass_medium_02`, `shrub_01..04`, `weed_plant_02`, `fern_02`),
both free and redistributable.

**This is a constraint RELIEVED, not a problem created.** The objective's
zero-purchase rule is satisfied for the park's vegetation today, and the decision
that was being held back for LO does not need to be taken. What does still need
doing is recording the Poly Haven / ambientCG provenance in `README.md`
(outcome #11), which is a documentation task, not a licence question.

### 3. "4 lights have no lamp geometry, ParkWallLamp floats on no wall"

**Stale as written — 11 `SM_Park_Lamp` actors exist**, with 11 `PointLight`s in the
level. ⚠ **But the pairing is `UNVERIFIED`:** `get_actor_location()` failed for all
11 lamp actors (the `loc` field came back empty), so this census **cannot** say
each lamp stands at a light. That check needs a location re-read, and until then the
honest statement is "the geometry exists" and not "every light has its fixture".

## Limits of this instrument, stated rather than buried

- `loc` is empty for all 11 lamps. Positions were not obtained, so this census
  proves **existence and count**, never **placement**.
- 25 of 314 actors carry no static mesh. That is expected — point lights,
  volumes and spawn points have none — but it means "actors with no mesh" is not
  by itself a defect signal.
- `read_errors=339` counts every `get_editor_property` miss across the loop,
  including the normal misses for actors that have no `static_mesh_component` at
  all. It is not 339 broken actors.

## What this does NOT settle

The park's **ground material** and **enclosure** remain open. Those were the two
shots the eyes gate refused to certify (`NEAR-BLACK-CHECK-FRAME`), and a census
says nothing about either. The "visible 10 m tile grid" item is also untouched —
the decisive test named in the carried state, swapping the ground slot to
`M_MetalPlates006` and re-rendering the same camera, has still not been run.
'''
open(r"E:\GNight\Research\evidence\park_census_2026-10-01.md","w",encoding="utf-8",newline="").write(note)
print("evidence note written")

# ---------- 2. correct AGENTS.md ----------
p = r"E:\GNight\AGENTS.md"
s = io.open(p, encoding="utf-8").read()

old_row = "| Trees in the park | None. Birch closed on existence and licence, blocked on retrieval (`HTTP 401`) |"
new_row = ("| Trees in the park | \u2705 **REFUTED AND CORRECTED \u2014 there are 153 vegetation actors, "
           "67 of them trees** (`SM_ParkTree_Decid` 15, `SM_ParkTree_Broad` 14, `SM_ParkFir` 14, spruce 7+7, "
           "pine 3+3, dead trunks 4). Census: `Research/evidence/park_census_2026-10-01.md`, "
           "`_staging/park_census.json`. **There is no birch anywhere** \u2014 no asset, no actor \u2014 so the "
           "`HTTP 401` blocker **never gated anything**: the trees are Poly Haven + ambientCG, both free. "
           "The decision that was being held for LO does not need taking; recording that provenance in "
           "README.md does |")
assert old_row in s
s = s.replace(old_row, new_row, 1)

old_login = ("- **No logins without the owner's say-so.** Sketchfab returns `HTTP 401` anonymously; one free\n"
             "  account would unblock the birches. **That decision is LO's, not an agent's.**")
new_login = ("- **No logins without the owner's say-so.** Sketchfab returns `HTTP 401` anonymously; one free\n"
             "  account would unblock the birches. **That decision is LO's, not an agent's.**\n"
             "  \u2705 **MOOT, measured 2026-10-01: there is no birch** \u2014 no asset under `Content\\`, no actor in\n"
             "  `L_ParkNight` (`_staging/park_census.json`, `anything_named_birch` empty). The park's trees are\n"
             "  Poly Haven + ambientCG, which are free. The rule stands for any *future* login need; nothing in\n"
             "  the park currently requires one.")
assert old_login in s
s = s.replace(old_login, new_login, 1)

io.open(p,"w",encoding="utf-8",newline="").write(s)
print("AGENTS.md: 2 corrections applied")