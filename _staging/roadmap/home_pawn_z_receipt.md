# Home pawn z 334.2 vs "marker z 81.0" — receipt

Lane: read-only investigation (no editor, no build, no project edits, no commits).
Date: 2026-12-07. HEAD: `b0cb55e`. Map on disk: `Content/GrandpaNight/Maps/L_HomeDawn.umap`, 201 263 B, mtime 2026-12-06 19:58:15.
Question (ROADMAP §4 P2, `docs/ROADMAP.md:256`): "Home pawn z 334.2 vs marker z 81.0 unexplained".

## Verdict (one line)

**The 81.0 is not a marker and was never in the map — it is a 2026-10-01 homecol script value (`_staging/homecol_close.py:55` `LIFT = 81.0`, applied at `:172` as `floor_z 0.0 + 81.0`) that was saved into the working tree and overwritten 90 minutes later, before any commit; the shipped `PlayerStart_0` is z 342.0 (live editor census, and every committed revision from `e88fe37` on), which is courtyard navmesh 260 + the 82 cm capsule half-height (`GNCharacter.cpp:54`), and the pawn's 334.2 is 334.196438 = the same 82 cm above a blocking surface at 252.196438 — i.e. the pawn spawns 7.80 cm *below* the authored start, on the courtyard geometry, at the authored XY. "334.2 vs 81.0" compares a runtime pawn to a value that only ever existed in an uncommitted editor state.**

## 1. Where the 81.0 came from — a script value, saved once, never committed

The 2026-10-01 "homecol" session authored it:

- `_staging/homecol_close.py:55` — `LIFT = 81.0`
- `_staging/homecol_close.py:171-172` — `floor_z = pj[2]` (`0.0` for the authored (700,400)); `z_ps = round(floor_z + LIFT, 1)` → `81.0`
- `_staging/homecol_close.py:179-182` — its own rationale: *"park precedent nav_island_report.txt:48 PlayerStart z=101 on ground z=20 -> +81 = half the 164 cm player capsule."*
- `_staging/homecol_close.py:194-196` — `a.set_actor_location(unreal.Vector(700.0, 400.0, z_ps), False, True)`
- `_staging/homecol_final4.json` — `"level_saved": true`; `playerstart_justification.playersstart_z = 81.0`; `playerstart_actions[0].moved_to = [0, 0, 81.0]` (the x,y in that record are 0 — a record artefact; the setter's own argument is `unreal.Vector(700.0, 400.0, z_ps)` and the disk readback below says 700,400)
- Read back from disk by the next session of the same day: `_staging/homecol_pie.json:6` — `"PlayerStart FROM DISK: [{\"name\": \"PlayerStart_0\", \"label\": \"PlayerStart_Home\", \"loc\": [700.0, 400.0, 81.0]}]"`; `_staging/homecol_pie1.log:3269` (log open `2026.10.01-07.23.41`) — `[HCLOAD] READY world=L_HomeDawn nav_ready=True nav_under_start=(700.0, 400.0, 0.0) playerstart=[('PlayerStart_0', 700.0, 400.0, 81.0)]`

**No committed revision of the map contains it.** Byte scan of all 12 git revisions of `Content/GrandpaNight/Maps/L_HomeDawn.umap`, exact little-endian f64 triples `(700,400,z)` (plus an f32 probe for 81.0):

| revision | date | size | `(700,400,z)` present |
|---|---|---|---|
| `70821d1` | 2026-09-28 | 97 848 B | `0.0` |
| `0e650c1` | 2026-09-28 | 104 990 B | `0.0` |
| `d5f3d9c` | 2026-09-29 | 102 542 B | `0.0` |
| `180aa7f` | 2026-09-29 | 106 475 B | `0.0` |
| `b607fb4` | 2026-09-29 | 104 697 B | `0.0` |
| `7f88fe9` | 2026-09-29 | 145 245 B | `0.0` |
| `e88fe37` | 2026-10-01 13:52:47 | 195 999 B | `334.1964383125305` + `342.0` |
| `d220efd` | 2026-10-01 14:40:19 | 147 135 B | `334.196438` + `342.0` |
| `b9cef4a` | 2026-10-02 17:27:36 | 147 520 B | `342.0` |
| `db97363` | 2026-10-06 09:58:45 | 147 622 B | `342.0` |
| `0ada07f` | 2026-10-13 21:11:56 | 200 583 B | `342.0` |
| `ce1fa9e` | 2026-12-07 09:26:09 | 201 263 B | `342.0` |

**`(700,400,81.0)`: 0 hits in every revision, f64 and f32.** The instrument is authenticated: the same scan reproduces four census-coordinate actors exactly — `(400,0,250)` NavMeshBoundsVolume_0, `(700,700,93)` NavModifier_Well, `(700,-710,300)` AudioVolume_4 HZ_H0_Courtyard, `(700,700,60)` TP_Well.

Timeline: the homecol save (81.0) happened before the `homecol_pie1` readback (10-01, log-internal 07:23). The next commit that touches this map, `e88fe37` (10-01 13:52:47), already carries `342.0`. The 81.0 existed only in the editor working tree between those two saves.

## 2. What the shipped `PlayerStart_0` actually is

- Live editor census: `_staging/w6_home_census.json` — `{"class": "PlayerStart", "name": "PlayerStart_0", "label": "PlayerStart_Home", "loc": [700.0, 400.0, 342.0]}`
- Same value in every committed revision from `e88fe37` (2026-10-01 13:52) through HEAD `ce1fa9e` (2026-12-07), per the table above.
- `342.0 = 260.0 + 82.0`: courtyard navmesh z 260 plus the player capsule half-height 82 (`GNCharacter.cpp:54` `GetCapsuleComponent()->InitCapsuleSize(34.0f, 82.0f)`).
- Navmesh z 260 in the courtyard, two independent engine reads: `_staging/w21_sweep_L_HomeDawn_143020.log:3213` — `threat nav projection threat='BP_Threat_C_0' requested=(624,1197,348) projected=(624,1197,260) standing=(624,1197,356) capsule_half_height=96cm`; and `_staging/homecol_final4.json` per-mesh — `SM_Home_Courtyard ... proj={"ok": true, "x": 700.0, "y": 652.0, "z": 260.0}`. Recast's navmesh sits one cell height above the walkable surface; 260 = courtyard surface 250 + cell height 10.

## 3. Where the pawn's 334.2 comes from

Primary runtime receipt, `_staging/w21_sweep_L_HomeDawn_143020.log` (run 2026-10-11 09:30, world `L_HomeDawn`):

- `:3208` `[GNLog] playerstart candidates=1 selection=engine (no choice to make) engine_pick=PlayerStart_0`
- `:3217` `[GNLog] menu world paused=1`
- `:3262` `[W7CAM] pawn at start = {... "pawn": "GNCharacter_0", "pawn_class": "GNCharacter", "loc": [700.0, 400.0, 334.2]}` — read while the world was paused
- `:3264` `[GNLog] menu world paused=0`
- `:3278` `[GNLog] character floor probe ARMED floor_z=250.0 pawn_origin_z=334.2 gap=84.2cm - movement input is now gated on a floor 200.0cm ahead`
- `:3279` `[GNLog] character floor datum latched floor_z=334.2 margin=150.0 probe_ahead=200.0 floor_under_pawn=1 from pawn origin at loc=(700.0,400.0,334.2)`

`_staging/w21_result_L_HomeDawn.json`: `pawn.samples` has **82** entries, t = 13.5 s … 419.5 s, and **all 82 are exactly `[700.0, 400.0, 334.2]`** (one distinct value) — the pawn is stable for the whole night, not falling; `map_assert.all_three_agree = true` (`pie_world = L_HomeDawn`, `world_path_name = /Game/GrandpaNight/Maps/UEDPIE_0_L_HomeDawn.L_HomeDawn`).

Arithmetic:

- `334.2` is `334.196438` (the stored value in `d220efd` is the exact double `334.196438`; `e88fe37` holds the f32-widened `334.1964383125305`).
- `334.196438 − 82.0 = 252.196438` — the capsule bottom.
- `342.0 − 334.196438 = 7.803562` — the pawn sits 7.80 cm below the authored PlayerStart.
- `252.196438 − 250.0 = 2.196438` — the capsule bottom is 2.196 cm above the floor the character's own Visibility trace reports (`floor_z=250.0`).
- **`2.196438 < MAX_FLOOR_DIST = 2.4f`** (`E:/fortnite/UE_5.9/Engine/Source/Runtime/Engine/Private/Components/CharacterMovementComponent.cpp:99`). That is why the pawn is legally "walking" at that height and never falls: the engine's own floor tolerance is 2.4 cm, and the pawn is inside it. This explains the *stability*, not the origin, of the 2.196 offset.

Both XY numbers are the authored ones. Only Z differs, by 7.80 cm, between the PlayerStart and the pawn — no horizontal drift, so the spawn location *is* `PlayerStart_0`'s XY.

## 4. Geometry facts at XY (700,400)

World `(700,400)` is builder `(700,−400)` — the courtyard interior (world y = −builder y; verified by three census actors: `TP_Well [700,700,60]` = builder `(700,−700,60)`; `TP_Courtyard [700,1000,0]` = builder `(700,−1000,0)`; `Bottle`-class lights in the flat at negative world y).

- `_staging/geo/gen_home.py:274` — `V0 = (0.0, 1400.0, -1260.0, -160.0)  # H0 courtyard`; builder `(700,−400)` lies inside it.
- `_staging/geo/gen_home.py:251` — `CEIL = 250.0`; `:253` `SLAB = 20.0`; `:257` `H = CEIL + SLAB = 270`.
- `_staging/geo/gen_home.py:662` — courtyard ground quad at `z = −2.0`.
- `_staging/geo/gen_home.py:679-682` — the three boundary walls, each `box_z(..., -2.0, ..., 252.0)`; `box_z` is `box((x0,y0,z0),(x0+sx,y0+sy,z0+sz))` (`:129-130`), so `sz` is a **size**: wall tops at `−2 + 252 = 250.0`.
- `_staging/homecol_final4.json` per-mesh world bounds (measured in the editor): `SM_Home_Courtyard` z `−6.0 … 250.0`, x `−120 … 1520`, y `24 … 1280` — **the only Home mesh whose XY footprint contains (700,400)**; `SM_Home_Walls` z `−7 … 250` but y `−666.6 … 186.2`; `SM_Home_Ceiling` z `230 … 250`, y `−640 … 160`; `SM_Home_Roof` z `270 … 420`, y `−664 … 184`; `SM_Home_Well` z `0 … 186`, y `644.6 … 755.4`. **No Home mesh reaches above z = 250 at (700,400).**
- `Source/GrandpaNight/Character/GNCharacter.cpp:54` — `InitCapsuleSize(34.0f, 82.0f)`; no runtime capsule resize exists anywhere in `Source/GrandpaNight` (grep: `SetCapsuleHalfHeight`/`SetCapsuleSize` = 0 production hits; the only capsule writes are this constructor and `GNThreat.cpp:891`).
- Volumes cannot hold the pawn: `ANavMeshBoundsVolume` and `ANavModifierVolume` brushes are `NoCollision` (`E:/fortnite/UE_5.9/Engine/Source/Runtime/NavigationSystem/Private/NavMesh/NavMeshBoundsVolume.cpp:38`, `.../NavModifierVolume.cpp:44`), as is `AAudioVolume` (`.../Engine/Private/AudioVolume.cpp:67`).

## 5. The spawn path — no project-side Z offset exists

Project side (`Source/GrandpaNight/GrandpaNightGameMode.cpp`):

- `:80` `DefaultPawnClass = AGNCharacter::StaticClass();`, `:88` `PlayerControllerClass = AGNMenuPlayerController::StaticClass();`
- `:559` `AGrandpaNightGameMode::ChoosePlayerStart_Implementation`; `:564` `Super::ChoosePlayerStart_Implementation(Player)`; `:591` the one-candidate log `"[GNLog] playerstart candidates=%d selection=engine ..."` — **no location adjustment and no Z logic in this branch**.
- `GNCharacter.cpp:446-498` `BeginPlay` — no teleport; `:510` `Tick` calls `UpdateFloorContainment` first; `:1248` `UpdateFloorContainment`; `:1271` `TraceFloorUnder(Location, …)` (a `LineTraceSingleByChannel(..., ECC_Visibility, ...)`, `:1199-1216`); `:1284` the ARMED log; `:1330` the datum latch; the **only** teleport in the class is the below-floor rescue at `:1448` (`SetActorLocation(FloorSafeLocation, false, nullptr, ETeleportType::TeleportPhysics)`), and `GNVerbDriver.cpp:1553` (guard restore). The datum latched at `334.2`, which is the pawn's **origin**, not its feet — `FloorDatumZ = Location.Z` (`:1327`).

Engine side (UE 5.9 sources, all pointers re-read this session):

- `.../Engine/Private/GameModeBase.cpp:1214` `SpawnDefaultPawnFor_Implementation`; `:1219` `FVector StartLocation = StartSpot->GetActorLocation();` — **no offset, no trace, no projection**; `:1225` `SpawnDefaultPawnAtTransform_Implementation` (`FActorSpawnParameters SpawnInfo` at `:1227`); `:1264` `RestartPlayerAtPlayerStart`, `:1277` `FRotator SpawnRotation = StartSpot->GetActorRotation()`.
- `.../Engine/Private/Pawn.cpp:93` — `SpawnCollisionHandlingMethod = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;` — a pawn DOES run the spawn-collision path (unlike a plain actor, whose `Undefined` maps to `AlwaysSpawn`: `Actor.cpp:4517-4518`).
- `.../Engine/Private/LevelActor.cpp:1142-1279` `UWorld::FindTeleportSpot`: returns immediately when `!EncroachingBlockingGeometry(...)` (`:1155`); otherwise `TestLocation.Z += Adjust.Z` (`:1202`) and re-tests. It can only move a pawn that **encroaches** blocking geometry at spawn.
- `.../Engine/Private/Components/CharacterMovementComponent.cpp:99` — `MAX_FLOOR_DIST = 2.4f`.

So the only Z-producing mechanisms between the PlayerStart's 342 and the pawn's 334.2 are engine-side: the spawn-time `AdjustIfPossibleButDontSpawnIfColliding` path, or the first movement tick. **It cannot be a gravity fall before the menu pause:** `:3208` (pick) and `:3217` (pause) are 18 ms apart, and free fall covers ~0.14 cm in one 60 Hz frame — not 7.8 cm.

## 6. What this settles for the ROADMAP row

`docs/ROADMAP.md:256` "Home pawn z 334.2 vs marker z 81.0 unexplained" is **not a spawn defect**. The 81.0 has no standing: it was a same-day script constant, saved once and overwritten before any commit; every committed map and the live census put `PlayerStart_0` at `(700,400,342.0)`. Against that start the pawn is at the authored XY, 7.80 cm lower in Z, on the courtyard geometry, and stable for 419.5 s. The same row's other citation, `Research/home_level_unwinnable_2026-10-05.md:276`, independently reads the pawn at `(700,400,334.2)` = the authored `PlayerStart_0` XY with `SPAWN_WARN: NONE`.

## 7. UNVERIFIED — and the exact measurement the editor lane must take

1. **The surface at z = 252.196438 is not identified.** All 19 Home meshes at XY (700,400) top out at z = 250.0 (`homecol_final4.json`), and volumes are `NoCollision`; yet the pawn rests with its capsule bottom at 252.196438 while the character's own Visibility line trace reports the floor at 250.0. Either the courtyard's simple-collision hull is ~2.2 cm above its render bounds, or a second blocking body exists at that XY. `UNVERIFIED`.
2. **The mechanism of the 7.803562 cm drop is not directly logged** — spawn-time `FindTeleportSpot` adjust vs. first-tick character movement. Both are engine-side and not instrumented in the w21 run. `UNVERIFIED`.
3. **The identity of the `(700,400,334.196438)` vector in `e88fe37`/`d220efd` is not the PlayerStart.** Both revisions store `(700,400,342.0)` **and** `(700,400,334.196438)`; from `b9cef4a` on, that second triple is gone and `(780,-900,400)` appears. The triple belongs to an actor/component the lighting passes relocated `(780,-1500,300)` → `(700,400,334.196438)` → `(780,-900,400)`; it is not the SkyLight (`(760,-240,240)` constant in all 12 revisions), not the SkyAtmosphere (`(760,300,400)` constant), not the DirectionalLight (`(900,-240,2000)` constant), and no 10-17 census actor sits at either `334.196` or `(780,-900,400)`. Identity `UNVERIFIED`; irrelevant to the spawn (it is not the start).

**Named measurement for the editor lane** (one pass, `-ExecutePythonScript`, following AGENTS §3 trap 7 — `load_level` **once**, then assert the map three ways: `get_current_level()`, the engine's `UEDPIE_0_L_HomeDawn` copy line, and a literal `World->GetMapName()` print):

1. `PlayerStart_0.get_actor_location()` — expect `(700.0, 400.0, 342.0)`; if it is anything else, the working-tree map has diverged and that is the whole answer.
2. From `(700, 400, 342)`, a **capsule sweep** down 200 cm with the pawn's own shape (`unreal.Capsule(34, 82)` / `sweep_single_by_channel(..., ECC_Pawn, ...)`) and, at the same XY, a **line trace** down (`ECC_Visibility`), each reporting the hit actor name and `impact_point.z`. The line trace should give 250.0; the capsule sweep's hit actor + Z identifies or refutes the 252.196438 surface.
3. Optionally, the same pair from `(700, 400, 300)` to remove any dependence on the spawn height.

If (2) reports the courtyard mesh at 252.196438, the row is fully closed: the pawn rests on its simple collision and the 2.196 cm is a collision-vs-render delta. If it reports a different actor, that actor is holding the player 2.2 cm above the visual floor and should be named in the row.

## 8. Pointer hygiene for this receipt

Every line number above was read in this session. Two previously inherited pointers were found stale and are corrected here: the capsule constructor is `GNCharacter.cpp:54` (not `:51`, which is now `PrimaryActorTick.bCanEverTick = true;`), and `_staging/w21_result_L_HomeDawn.json` holds **82** pawn samples (not 35). `gn.night.autoplay` timing from the same log: `:3261` `[W7CAM] world=L_HomeDawn map ok; gn.night.autoplay issued at t=13.38`.
