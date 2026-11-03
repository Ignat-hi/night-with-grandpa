# w76 — "where is the gameplay, and why can't I get into the park?"

Receipt for the 2026-11-02 playtest report. Two sentences from the owner, one defect:
**the park was sealed and the player spawned outside it, facing away**, so the night ran with
nothing to find. Everything below is measured in this session; every `file:line` was re-read
before it was written here.

Supersedes nothing. Extends `Research/w74_playtest_fixes_2026-11-02.md` (camera-relative
movement, cloak preview material), which is the same playtest's other half.

---

## 1. The diagnosis: a level-placement defect, not a code defect

Three authored transforms disagreed with the level they were meant to serve. None of them is
C++ — the GameMode's centroid spawn rule, `CanPawnFitAt`, the chase beats and the AI were all
working correctly **on the wrong inputs**.

| Actor | Was | Is | Why it mattered |
|---|---|---|---|
| `PlayerStart_0` (`PS_Ignat`) | `(2100, -2100, 200)` yaw 0 | `(-240, -1050, 103.1)` yaw 90 | 2975 cm from the geometry centroid, 340 cm past the **east** inner face and 990 cm south of the **south** one, looking **away** from the park. The centroid rule picked the nearest marker correctly and the player spawned on an empty moonlit slab with the park 30 m behind him. |
| `ParkGate` | `(0, -1150, 0)` yaw 0 | `(-147.5, -1297.5, 0)` yaw -90 | The leaf filled the 330 cm opening and left 17.5 cm a side against a 44 cm agent radius, so the park was closed to the navmesh, not merely to the eye. Swinging it 90° outward about its west edge gives a measured **306.3 cm** clear doorway (`_staging/w76_park_fix.json`, `gate_free_width_cm`). |
| `BP_Threat_C_0` | `(-2500, 1500, 116)` | `(300, 900, 103.1)` | 741 cm **outside** the wall ring, so his `WanderRadius=1800` disc covered only the north-west corner of a park nobody could enter. Now 2023 cm from the spawn - inside his own level, and not an instant jumpscare. |

Edit applied by `_staging/w76_park_fix.py` (launcher `_staging/w76_park_fix_go.ps1`, result
`_staging/w76_park_fix.json`). Census before and after is unchanged: 289 `StaticMeshActor`,
2 `PlayerStart`, 11 `PointLight`, 1 `BP_Threat_C`, 1 `TargetPoint`, 3 `AudioVolume`.

**The nearest-first placement is a trap, and it fired once.** The first threat position tried
was `(-300, -900)` - **162 cm** from the player, i.e. in his face at spawn. 2023 cm is the
second attempt and the number that shipped.

---

## 2. The regression I caused, and the real reason it happened

The level edit saved the map, and the map came back **77 559 B smaller** (669 675 ->
592 116). That was not compression: the save ran **before the load-time Recast bake finished**,
so no nav tiles were serialised. Consequences, in order:

1. The packaged build drew a red on-screen **`NAVMESH NEEDS TO BE REBUILT`** on the menu. That
   string is `NavigationSystem.cpp:6254`, raised only when `IsNavigationDirty()` and the build
   cannot regenerate - `SupportsNavigationGeneration()` is `bSupportRebuilding`, false in a
   game build (`:6238-6256`). **A packaged build can report this; it can never repair it.**
2. The park had **no navmesh**: `project_point_to_navigation` returned `None` at **6 of 6**
   known-floor points, measured 6/6 before the repair
   (`_staging/w76_nav_rebuild.json`, `projections_before`).
3. Unbaked = the silent AI blocker this project has been burned by twice. It presents as "the
   AI is dumb", with no error, no log line and no assert.

### 2.1 Two attempts that failed for the same reason, and the reason was not `-unattended`

| Attempt | What it did | What the log said |
|---|---|---|
| `RebuildNavigation` synchronously from a `-ExecutePythonScript -unattended` run | executed the command, then saved | `LogNavigationDataBuild: UNavigationSystemV1::Build started...` then `LogNavigation: Warning: ... Navigation NOT building because navigation build is locked (flags: 0x20).` |
| same, with a slate post-tick poller registered for later | `[GNNAV] post-tick poller registered` | `LogExit: Editor shut down` at **frame 4**, the poller never ran once |

`0x20` is `1 << 5` = **`ENavigationBuildLock::AsyncLoadLock`** (`NavigationSystem.h:110`,
*"used in editor worlds to prevent automatic update when loading a map using async loading"*).
The script runs while the map is still async-loading, `Build()` is refused, and the release path
is `ELockRemovalRebuildAction::NoRebuild` (`NavigationSystem.cpp:1453`) - **nothing re-bakes it
for you afterwards.** Hence the retry loop: a single request against a locked system is
indistinguishable from a working rebuild until you look at the tiles.

And the editor death was **not** `-unattended`. Removing that flag changed nothing. The gate is:

```cpp
// Engine/Plugins/Experimental/PythonScriptPlugin/.../EditorPythonExecuter.cpp:74
if (!UEditorPythonScriptingLibrary::GetKeepPythonScriptAlive()) { RequestExit(); return; }
// :128  GEngine->HandleDeferCommand(TEXT("QUIT_EDITOR"), *GLog);
```

So `-ExecutePythonScript` closes the editor on the next tick unless the script sets
`unreal.EditorPythonScripting.set_keep_python_script_alive(True)`. It now does, and the log
records it: `_staging/w76_nav_rebuild.log:3159`
`[GNNAV] keep-alive set: True (without this the editor quits on the next tick)`.

### 2.2 The fix, and the instrument that decided it was done

`_staging/w76_nav_rebuild.py`, launcher `_staging/w76_nav_rebuild_go.ps1`:

1. set keep-alive, assert the map three ways (AGENTS.md §3 trap 7);
2. request `RebuildNavigation` (the exec command that calls `UNavigationSystemV1::Build()`,
   `NavigationSystem.cpp:5659-5662`) **every 15 frames** until the lock clears;
3. decide completion on the **navmesh itself** - 6 standing points projected with an explicit
   `query_extent`, needing >= 3 hits - never on a clock;
4. save through 4 routes, then quit.

Result (`_staging/w76_nav_rebuild.json`, `_staging/w76_nav_rebuild.log:3240`):

```
[GNNAV] finishing (bake answered) at tick 136 after 10 build request(s); 5 of 6 points on the navmesh
before: plaza=False spawn=False threat=False west=False east=False corridor=False
after : plaza=True@(53,2,-106.4,20) spawn=True@(-240,-1026,20) threat=True@(300,900,20)
        west=False east=True@(1200,608,170) corridor=True@(17.2,-943.1,20)
```

`before` 6/6 miss / `after` 5/6 hit is a **negative control**: the instrument can say no.
`west` at `(-1200, 600)` still misses and is reported as missing, not smoothed over.

On disk: `L_ParkNight.umap` **592 116 B (17:54:34) -> 669 981 B (18:41:24)**, i.e. **+77 865 B**
of tiles. The launcher's gate is that growth - *a save is not a save until the file changes.*

---

## 3. Trap found on the way: `Copy-Item` freezes the timestamp, so UBT skips the file

The load-bearing revert (section 5) was applied, built, tested; then the green file was restored
with `Copy-Item` and rebuilt - and the suite stayed **red**. Cause: `Copy-Item` preserves the
source `LastWriteTime`, the restored `.cpp` was *older* than the `.obj` built from the reverted
copy, and UBT - which is timestamp-driven - never recompiled it. Measured:
`cpp mtime before touch: 2026-11-02 17:58:33` against a build that ran at ~18:03. Touching the
file fixed it. **After restoring a file, touch it before rebuilding.**

---

## 4. Test changes - constants are measurements, assertions are claims

`Source/GrandpaNight/Tests/GameplayParkTests.cpp`:

* `ThreatSpawnX/Y` `-2500/1500` -> `300/900`, `PlayerStartX/Y` `2100/-2100` -> `-240/-1050`,
  each with its dated provenance in the comment.
* `FGNParkSpawnAnchorIsTheDesignStartTest` rewritten: `DesignSpawnX/Y = -240/-1050`, new
  `InnerSouthY = -1110`, and the file's new **load-bearing** assertion - *the spawn the game
  uses is INSIDE the walled park* - which is the claim the playtest was about.
* Three `TestFalse` **CHARACTERISATION** assertions that documented the old, broken state were
  re-pointed at the shipped one (plaza reach flipped to `TestTrue`, `ToWall` flipped to `<= 1.0`,
  objective test re-pointed to 2136 cm).
* `Source/GrandpaNight/GrandpaNightGameMode.cpp`: a dated `CORRECTION 2026-11-02` block after the
  PlayerStart comment. The rule is unchanged; the old coordinates are recorded **as history**
  rather than deleted, because the code comment is the only place the rule's inputs live.

### Load-bearing proof (a test that cannot fail on the old code is not a test)

Six constants reverted to the pre-fix level values, editor rebuilt, full suite re-run
(`_staging/testrun_w76_revert_nullrhi_nullrhi.log`):

```
found 246 / verdict 246 (Success 243 + Fail 3)
Result={Fail} Name={TheDesignSpawnIsInsideThePark}
Result={Fail} Name={PatrolDiscMissesThePlazaAndTheObjective}
Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels}   <- the intentional red
```

Exactly the two new assertions and nothing else moved. Their own failure text:
`:4316` *"Expected 'FIXED 2026-11-02: the spawn the game uses is INSIDE the walled park -
(2100, -2100) against the inner rect X[-1760..1760] Y[-1110..1460]...' to be true."*

---

## 5. Green gates

| Gate | Result |
|---|---|
| Build | `_staging/w63_build_all.ps1` -> Editor Dev / Game Dev / Game Ship all `Result: Succeeded` |
| Suite `-nullrhi` | **246 found / 245 Success / 1 Fail / MISSING 0** (`_staging/testrun_w76_green2_nullrhi_nullrhi.log`) |
| Suite RHI | **253 / 252 / 1 / MISSING 0** (`_staging/testrun_w76_green2_rhi_rhi.log`) |
| The one red | `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` - red on purpose, unchanged from baseline |
| Cooks | `_staging/w63_cook.ps1` -> `DEV_EXIT=0`, `SHIP_EXIT=0`, `ALL COOKS OK` |
| Archive bytes | Dev exe `DA1297F4...3405146` 360 312 320 B == `Binaries\Win64\GrandpaNight.exe`; Ship exe `E04749C6...7A70375` 180 853 248 B == `...-Win64-Shipping.exe` (non-null hashes verified) |
| Paks | Dev 12 574 786 B `5C1E5C57...B3A6A2C`; Ship 12 565 945 B `3EAAFB06...CC333B6` (Dev pak hash changed from the pre-bake cook, `059DE324...ABED65`) |

---

## 6. The packaged run - what the playtest asked for, on screen

Fresh process, Development archive, real mouse and keyboard input.

**6.1 The red warning is gone.** The menu frame `_staging/w76_b_menu.png` carries no
`NAVMESH NEEDS TO BE REBUILT`; the previous cook's frame (`_staging/w76_shot_a_spawn.png`) did.

**6.2 The spawn is the authored start, inside the park**, and the engine agrees:
`_staging/w76_run2.log:1747`
`playerstart candidate label=PlayerStart_0 ... loc=(-240.0,-1050.0,103.1) dist_to_centroid=1030.4cm pawn_fits=1`,
`:1749` `playerstart SELECTED ... engine_would_have_picked=PlayerStart_0`.
Then `:1896` `character floor datum latched ... at loc=(-240.0,-1050.0,101.3)`.
`_staging/w76_c_spawn.png` is the frame: gazebo, paved path, lamp post, benches, iron fence.

**6.3 Movement works and the level is walkable** - `_staging/w76_d_walk.png`, taken after holding
`W` for 3 s: the camera is under the gazebo, looking through its railings at the lamp and the fence.

**6.4 The gate is open, and it is passable in both directions** - the defect the report named.
`_staging/w76_i_outside.png` is taken from **outside** the wall facing north: the leaf is swung
outward on its hinge and the doorway is clear with the park visible through it. The crossing is
also in the telemetry, as positions rather than impressions -
`_staging/w76_run4.log:2026` `player=(10,-1074,101)` (inside, at the doorway) ->
`:2086` `player=(-3,-2029,101)` (900 cm outside, dead centre of the doorway) - and the player
then walked back north through it.

**6.5 The AI is alive on the new navmesh, and the escalation ladder reaches `Attack`.**
`_staging/w76_run2.log:1897` `threat move request state=Wander result=RequestSuccessful ...
threat_nav=on-mesh goal_nav=on-mesh cause=ok actor=(300,900,115)` - the antagonist is at his new
spawn, patrolling the plaza, `Wander` destinations at `(-546,-81)`, `(-1596,-190)`,
`(1995,-836)`, `(-10,2315)`, `(-362,1519)`: the whole park, not the north-west corner.
Then, with the player standing still: `:1980` `chase start beat=CHASE_1_YardSprint ... elapsed=60.0s`,
`:1991` `chase end ... outcome=Timeout elapsed=20.02s`, `:2020` `threat state -> Attack`,
`:2035` `night terminal state=Death trigger=jumpscare_handoff outcome=Caught ... elapsed_s=109.132`.

**6.6 The night is winnable.** A second fresh process, same archive:
`_staging/w76_run4.log:2127`
`night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000 elapsed_s=359.966 event=OnNightSurvived`,
with `CHASE_1` at 60 s and `CHASE_2_TowerClimb` at 180 s inside it. Frame:
`_staging/w76_k_inside_clean.png` - "Ночь пережита / Вы дожили до шести утра."

So the level now produces **both** endings on its own clock, which is what "gameplay" means here.

---

## 7. Instrument notes worth keeping

* `project_point_to_navigation` needs an **explicit non-zero `query_extent`**; the default
  `(0,0,0)` matches nothing (AGENTS.md §3 trap 6). Used here as a *completion* signal for an
  async bake: it answers `None` until tiles exist, which is exactly what a poller needs.
* The `~` console **does** open in the Development archive, but a `0xC0` tap delivered while the
  night is ending can land after the result screen - one frame showed the console's asset-registry
  help list on top of the "caught" screen. It opened late, not never.
* A frame can be useless without being wrong: `_staging/w76_j_inside_again.png` is the camera
  inside a low-poly tree canopy after walking back in. The crossing was already proven by the
  positions above, so the frame is kept as a known-ugly artefact rather than re-shot as evidence.

---

## 8. Still open (unchanged by this pass)

* `TargetPoint_0` at `(-2100, -2100)` is outside the walls, so the objective is still never
  patrolled. Documented open in `PatrolDiscMissesThePlazaAndTheObjective` rather than asserted
  away.
* The 100x bone-scale cloak bind, the non-finite Chaos cloth sim, the missing camera-cut track in
  the three Sequencers, and `r.AllowHDR` being `ECVF_ReadOnly` default 0 - all pre-existing and
  untouched.
* The navmesh must be re-baked after **any** geometry edit in the park, and the only way to prove
  it is the packaged frame plus a grown `.umap`. `bForceRebuildOnLoad=True` cannot help a shipped
  build.
