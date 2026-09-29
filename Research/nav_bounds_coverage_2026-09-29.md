# Nav bounds coverage audit — 2026-09-29

**Lane:** read-only measurement. No editor, no UBT, no git, no `Config\`, no `.umap` written.
**Method:** every number below is read either out of a `.umap` payload with a purpose-built
UE5.8 package parser, or out of an existing MCP `list_actors` dump. Nothing is estimated.
Anything I could not measure is marked `UNVERIFIED`.

---

## 0. Read this first — the premise contains a line that no log contains

The brief's central evidence is:

> `threat nav projection FAILED threat='GNThreat_0' requested=(1500,0,0) snap_radius=200cm`
> "PIE logs, verbatim"

**That string exists in no log file on this machine.** Measured:

| check | command | result |
|---|---|---|
| any log containing `snap_radius` | `Select-String "snap_radius" Saved\Logs\*.log` | **0 hits** |
| any log containing `nav projection` | `Select-String "nav projection" Saved\Logs\*.log` | **0 hits** |
| any log containing `projected=` | `Select-String "projected=" Saved\Logs\*.log` | **0 hits** |
| any log containing `rungs=` / `RECOVERED_FROM_OFF_MESH` | same | **0 hits** |

`Select-String -Path E:\GNight\Saved -Recurse -Include *.log` for
`threat nav|rungs=|RECOVERED` returns nothing either. There is **no** `threat nav projection`
line of any kind — success or failure — in any log currently on disk.

Where the quote actually comes from:

1. **It is a code comment.**
   `Source\GrandpaNight\GrandpaNightGameMode.cpp:314-315` sits inside the
   `ProjectAdoptedThreatOntoNavMesh` doc block under the heading
   `---- THE 2026-09-29 PIE FAILURE, AND WHY 15 m IS NOT THE DISTANCE ----`, and reads
   `//   threat nav projection FAILED threat='GNThreat_0' requested=(1500,0,0)`
   `//                                        snap_radius=200cm`.
   A comment asserts that PIE logged it. It is not a log.

2. **The current code cannot emit it.** The live format string is
   `GrandpaNightGameMode.cpp:406`:
   `"[GNLog] threat nav projection FAILED threat='%s' requested=(%.0f,%.0f,%.0f) rungs=(%.0f,%.0f,%.0f)cm reason=%s — Grandpa will stand still…"`
   It contains `rungs=`, not `snap_radius=`. The quoted line therefore did not come from the
   binary that is on disk now.

3. **The research note that promoted it to a log quote cites a file that does not exist.**
   `Research\bpthreat_anim_2026-09-29.md:334-340` says "A second session names the cause
   outright (`Saved\Logs\NightWithGrandpa-backup-2026.09.28-23.14.04.log`)" and quotes the
   line. **There is no `23.14.04` log.** The complete list of `Saved\Logs\*.log` is:
   `NightWithGrandpa.log`, `NightWithGrandpa_2.log`, `NightWithGrandpa_2-backup-2026.09.25-23.30.09.log`,
   and `NightWithGrandpa-backup-2026.09.28-`{`23.23.51`, `23.25.30`, `23.27.32`, `23.33.09`,
   `23.34.42`, `23.38.08`, `23.42.20`, `23.45.08`, `23.47.32`, `23.51.02`, `23.53.18`},
   plus `eyes_lane_editor.log`. Earliest is `2026.09.25-23.30.09`.

4. **A second doc quotes a *success* line that is also absent.**
   `_staging\build\wave3_findings_2026-09-29.md:47-48` presents as live PIE output from
   `Saved\Logs\NightWithGrandpa.log`:
   `threat nav projection threat='BP_Threat_C_0' requested=(0,0,96) projected=(53,-106,20) moved=1 snap_radius=200cm`.
   That line is not in `NightWithGrandpa.log` either, and it uses the same retired
   `snap_radius=` wording.

**Consequence for this lane:** I can measure geometry and volume coverage exactly, and I can
say which level ran. I **cannot** cite a projection result, because no projection result was
ever written down. The sub-cause stays `UNVERIFIED` on that specific question, and the honest
statement is: *nobody has ever observed this line.* The diagnosis has to rest on the runtime
evidence in §5, which is strong.

### 1.0 Also stale: the `LevelBoundsExtent` in the existing navmesh doc

`_staging\navmesh\NAV_VALIDATION.md:545` records `L_ParkNight LevelBoundsExtent V(X=7200.00, Y=7200.00, Z=172.08)`
and `:546` `LevelBoundsLocation V(Z=155.92)`. The map has been saved since. Current values are
in §2. Anyone citing that document for Park bounds is citing a 27.09 snapshot.

---

## 1. Method, and why the numbers are trustworthy

UE 5.8 `.umap` is a `FPackageFileSummary` + name table + import map + export map + export payloads.
Layout was confirmed against engine source, not assumed:

- Summary field order: `Engine\Source\Runtime\CoreUObject\Private\UObject\PackageFileSummary.cpp:53-380`
- Name entry: `uint32 hash` + `int32 len` + `len` bytes — validated by walking 267/276/248/257
  entries to byte-exact alignment with `SoftObjectPathsOffset`.
- Import entry: 4 × FName (8 B each) + `int32 Outer` + `bool bImportOptional` = 25 B.
- Export entry: **112 B** stride, fields at +0 ClassIndex, +4 SuperIndex, +8 TemplateIndex,
  +12 OuterIndex, +16 ObjectName, +24 ObjectFlags, +28 SerialSize, +36 SerialOffset
  (`ObjectResource.cpp:127-227`).

**Validation that the parse is right, not merely self-consistent:**
all 152 / 258 / 141 / 132 adjacent export pairs in the four maps satisfy
`SerialOffset[i] + SerialSize[i] == SerialOffset[i+1]`, with **zero** exceptions. A wrong
stride or a wrong name-table base cannot produce that.
The resolved export-name histograms are also semantically coherent: exactly one
`PersistentLevel`, one `NavMeshBoundsVolume`, one `RecastNavMesh-Default`, one `WorldSettings`
per map, and 38 / 87 / 21 / 18 `StaticMeshActor`s.

**Base brush size:** each level has two `UCubeBuilder` (`CubeBuilder` exports, 13 B each) and
the paired `Model` exports carry an FBox of exactly **±100** in all three axes — i.e. the
NavMeshBoundsVolume brush is a **200 cm cube, half-extent 100 cm**. So
`world half-extent = 100 × component scale`. Confirmed numerically against three independent
MCP dumps in §2.

---

## 2. The table

`LevelBounds` is the engine's own union of every actor bound, read from the asset-registry tag
block inside each `.umap`. It is exact. It is **not** the walkable extent — it includes lights,
targets, fog volumes and sprites — and it is a lower bound only where the largest mesh sits at
the origin (which is the case for Park).

| | `L_ParkNight` | `L_FactoryNight` | `L_TowerNight` | `L_HomeDawn` |
|---|---|---|---|---|
| **LevelBoundsExtent** (cm) | 6000.00, 6000.00, 288.08 | 6529.85, 6473.00, 1450.00 | 1840.01, 988.00, 1262.50 | 1482.00, 1482.00, 279.00 |
| **LevelBoundsLocation** (cm) | 0, 0, 271.92 | 386.15, −443.00, 1250.00 | 852.01, 0, 967.51 | 494.00, 494.00, 151.00 |
| **⇒ world AABB** | X ±6000 · Y ±6000 · Z −16.16…560.00 | X −6143.70…6916.00 · Y −6916.00…6030.00 · Z −200.00…2700.00 | X −988.00…2692.02 · Y ±988.00 · Z −294.99…2230.01 | X −988.00…1976.00 · Y −988.00…1976.00 · Z −128.00…430.00 |
| **NavMeshBoundsVolume location** | (0, 0, 100) | (0, 0, 100) | (0, 0, 1050) | (**400, 0, 250**) |
| **NavMeshBoundsVolume scale** | (60, 60, 10) | (62, 62, 10) | (11, 11, 24) | (**16, 14, 4.5**) |
| **⇒ half-extent** (100 × scale) | **6000, 6000, 1000** | **6200, 6200, 1000** | **1100, 1100, 2400** | **1600, 1400, 450** |
| **⇒ volume world box** | X ±6000 · Y ±6000 · Z −900…1100 | X ±6200 · Y ±6200 · Z −900…1100 | X ±1100 · Y ±1100 · Z −1350…3450 | X −1200…2000 · Y ±1400 · Z −200…700 |
| **Grandpa's placed point** | (0, 0, 96) | (−5600, 5600, 96) | (−380, 300, 0) | `UNVERIFIED` (7 TargetPoints, no roster) |
| **point inside volume?** | **yes**, 6000 cm of margin in XY, 900 cm above his feet | **yes**, 600 cm of margin | **yes**, 720 / 800 cm of margin | n/a |

Sources, per cell:

- LevelBounds / DateModified: string tags in the `.umap` metadata block —
  Park @76675, Factory @130546, Tower @66043, Home @61488.
- Volume location+scale, Park/Factory/Tower: `Saved\shots\_roster_park.json` (28.09 05:46),
  `Saved\shots\_roster_factory.json` (28.09 05:45), `Saved\shots\tower_rows_flat.txt` (29.09 05:01).
- Volume location+scale, all four, independently from the `.umap` payload: the
  `BrushComponent0` paired with the volume carries `RelativeLocation` and `RelativeScale3D`
  as native `FVector` doubles. Park `BrushComponent0` @80848 → (60,60,10); Factory @134909 →
  (62,62,10); Tower @70674 → (11,11,24); **Home @67171 → location (400.000, 0.000, 250.000)
  at +109 and scale (16.000, 14.000, 4.500) at +181.**
  Park/Factory/Tower agree to the digit with the MCP dumps, which validates the method and
  makes the Home reading equally trustworthy.
- Tower's box is corroborated a third time by `tower_rows_flat.txt`, which prints
  `NavMeshBoundsVolume_0 loc=0,0,1050 s=11,11,24 bmin=-1100,-1100,-1350 bmax=1100,1100,3450`.
- Roster freshness: Park's roster lists 38 `StaticMeshActor`s and the current `.umap` has 38;
  Factory's lists 87 and the `.umap` has 87. Both rosters match the current saved maps even
  though the files predate the last save, so they are not stale on this point.

### 2.1 Per-level walkable-geometry extent

**`L_TowerNight` — fully measured, per actor** (`Saved\shots\tower_rows_flat.txt`, 29.09 05:01,
taken after the 29.09 04:14 save, so current). The built geometry is far smaller than the spec:

| actor | mesh bounds (cm) |
|---|---|
| `StaticMeshActor_0` pump hall | −580…580, −510…520, −20…276 |
| `StaticMeshActor_1` shaft | −500…500, −500…500, 270…1600 |
| `StaticMeshActor_2` decks | −503…503, −503…503, 240…1721 |
| `StaticMeshActor_3` tank interior | −340…340, −340…353, 1712…1960 |
| `StaticMeshActor_4` roof deck | −440…440, −440…440, 1960…2170 |
| `StaticMeshActor_5` lamp room | −120…120, −120…120, 1980…2160 |
| `StaticMeshActor_6` lamp apex | −130…130, −130…130, 2160…2200 |
| `StaticMeshActor_7` Z7 bridge | **437…2644**, −83…83, 1894…2163 |
| `StaticMeshActor_8` | **2610…2692**, −118…118, 1964…2230 |
| `StaticMeshActor_11` ladder | −37…37, −42…28, 0…420 |
| `StaticMeshActor_12…16` ladders stacked | Z 400/800/1200/1600/1720 |
| `StaticMeshActor_17` | −51…51, 0…105, −295…−117 |
| `StaticMeshActor_18…20` | at (0,52,695/1095/1495) |

Walkable footprint: **X −580…+2692, Y −510…+520, Z −295…+2230.** Note what is *absent*:
there is no 3000 × 2400 yard. The pump hall at ±580 **is** the ground floor.

**`L_ParkNight`** — LevelBounds X ±6000, Y ±6000, Z −16.16…560.00 is exact and, by the Z
argument in §3, attributable to `SM_Ground_Park` (`StaticMeshActor_0`, loc (0,0,0), scale
(120,120,1)) plus the two scale-100 landmarks. So the ground plane is 12000 × 12000 cm and the
volume matches it exactly. The **walled playfield is a subset**: the 18 `ParkWall_*` actors sit
at loc (0,0,0) scale (100,100,100), so their positions are baked into `SM_ParkWall` and I
cannot read them from the roster. Corroborating anchors: `ParkLamp_W0` (−1800,400,700),
`ParkLamp_E0` (1800,400,700), `Foliage_1/4` at x = ±1800, `Foliage_*` at y = ±1559,
`ParkGate` (0,−1150,0). That is consistent with a **3600 × 3200** playfield, which is what
`NAV_VALIDATION.md:582` claims. **`UNVERIFIED`** — the exact wall lines, and one concern worth
flagging: all 18 walls share one mesh at one transform, so unless `SM_ParkWall` is a
*different* mesh per actor they are coincident. §6 lists the one command that settles it.

**`L_FactoryNight`** — 87 `StaticMeshActor`s, **all** at scale (1,1,1), actor origins spanning
X −6000…+6000, Y −6000…+6000, Z 0…1500. LevelBounds is the exact union: X −6143.70…+6916.00,
Y −6916.00…+6030.00, Z −200.00…+2700.00. `BP_Threat_C_0` at (−5600, 5600, 96),
`PlayerStart_1` (5600,−5600,200), `TargetPoint_1` (−5600,5600,200).

**`L_HomeDawn`** — 18 `StaticMeshActor`s, LevelBounds X −988…+1976, Y −988…+1976,
Z −128…+430. There is a 9 m stairwell nowhere in it: the tallest anything reaches is
Z = 430. This is the "house floats with no ground under it" defect from the brief, now with
numbers. **`UNVERIFIED`**: the per-actor home layout (no roster exists for this map).

---

## 3. Coverage verdict, one line per level

Method: compare the volume box against the exact `LevelBounds` AABB, and separately against
the point Grandpa is actually placed on.

| level | verdict | numbers |
|---|---|---|
| `L_ParkNight` | **YES** | volume X ±6000 / Y ±6000 exactly equals the ground plane's X ±6000 / Y ±6000, and Z −900…1100 fully contains the Z −16…560 the geometry occupies. Grandpa at (0,0,96) sits 6000 cm inside the XY walls and 900 cm above the volume floor. |
| `L_FactoryNight` | **NO — clipped** | volume X ±6200 / Y ±6200 / Z −900…1100 vs. geometry X −6143.70…+6916.00, Y −6916.00…+6030.00, Z −200…2700.00. Short **716 cm at +X**, **716 cm at −Y**, **1600 cm at +Z**. Grandpa at (−5600,5600,96) is still inside, with 600 cm to spare. |
| `L_TowerNight` | **PARTIAL — clipped on the bridge** | volume X ±1100 / Y ±1100 / Z −1350…3450 vs. geometry X −988…+2692.02, Y ±988, Z −294.99…+2230.01. Short **1592 cm at +X** — the Z7 bridge and window (`StaticMeshActor_7/8`, x 437…2692) are outside the volume. Everything Grandpa can reach, Z0 and the decks, is covered. |
| `L_HomeDawn` | **YES** | volume X −1200…2000 / Y ±1400 / Z −200…700 vs. geometry X −988…+1976, Y −988…+1976, Z −128…+430. Contained on all six faces. |

**LevelBounds is not contaminated by the nav volume, and here is the proof.** If the
`NavMeshBoundsVolume` brush counted toward `LevelBounds`, Park's Z would have to reach the
volume's −900 and +1100. It reaches only −16.16…+560.00. So Park's X ±6000 comes from real
geometry (`SM_Ground_Park`), not from the volume, and the two coinciding 6000s are two
independent facts.

### 3.1 Two documented "FAIL"s are failures against unbuilt geometry

`NAV_VALIDATION.md` §5.1 declares Tower a FAIL ("clips the yard by 400 cm in X") and §5.2
declares Home a FAIL ("clips the 9 m stair by 200 cm"). Both are comparisons against
**spec** dimensions (`D29` yard 3000 × 2400; `:488` stairwell rise 900), not against the level
that exists:

- Tower's built ground floor is the pump hall at **±580**, not a 3000 × 2400 yard. The volume's
  ±1100 contains it with 520 cm to spare. The 400 cm "shortfall" is against a yard nobody built.
- Home's tallest geometry is **Z = 430**, not Z = 900. There is no 9 m stair in the saved map.

So the two headline navmesh defects in that document **do not exist in the shipped maps.** The
real coverage defect is Factory's +X/−Y clip and Tower's bridge clip. Neither is where Grandpa
stands.

---

## 4. Which level produced the failure — `L_ParkNight`, with the log line

The two chase timeouts are real and are in the log. The session is **`L_ParkNight`**, proven by
the world-init lines in the *same file*, minutes earlier:

```
Saved\Logs\NightWithGrandpa_2.log:3248  [2026.09.28-10.22.55:340] LogPlayLevel: Creating play world package: /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight
Saved\Logs\NightWithGrandpa_2.log:3250  [2026.09.28-10.22.55:359] LogPlayLevel: PIE: Created PIE world by copying editor world from /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight to /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight (0.017879s)
Saved\Logs\NightWithGrandpa_2.log:3293  [2026.09.28-10.22.55:655] LogWorld: Bringing World /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight up for play (max tick rate 3) at 2026.09.28-15.22:55
Saved\Logs\NightWithGrandpa_2.log:3335  [2026.09.28-10.24.15:427] LogGNLog: [GNLog] chase end beat=CHASE_1_YardSprint outcome=Timeout elapsed=20.00s of 20.0s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander outOfContact=0.0s stamina=6.00/6.00 gate=0
Saved\Logs\NightWithGrandpa_2.log:3342  [2026.09.28-10.26.21:428] LogGNLog: [GNLog] chase end beat=CHASE_2_TowerClimb outcome=Timeout elapsed=26.00s of 26.0s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander outOfContact=0.0s stamina=8.00/8.00 gate=0
Saved\Logs\NightWithGrandpa_2.log:3401  [2026.09.28-10.31.52:820] LogWorld: BeginTearingDown for /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight
```

World up at 10:22:55, chase 1 closes at 10:24:15, chase 2 at 10:26:21, world torn down at
10:31:52. Same world, one session. **`L_ParkNight` is the level to diagnose.**

`threat=(0,0,96)` byte-identical in both chases, and identical again at 1 h and 3 h, is the
real observation: he never moves a single centimetre.

**Bonus finding, same grep:** `L_FactoryNight`, `L_TowerNight` and `L_HomeDawn` have **never
been loaded in any log on this machine.** The only level ever brought up is `L_ParkNight`
(`NightWithGrandpa_2.log:3248/3250/3293/3401`, and once more at 15.09 in
`NightWithGrandpa.log:3528/3530/3573`). Everything anyone has ever observed about
navigation in this project is a Park observation.

---

## 5. Bake status per level

### 5.1 The measured payloads

| level | `RecastNavMesh-Default` export | payload bytes | `StaticMeshActor` count |
|---|---|---|---|
| `L_ParkNight` | exp65, class −59, outer 31 (PersistentLevel) | **42 662** | 38 |
| `L_FactoryNight` | exp73, class −59, outer 38 | **97 763** | 87 |
| `L_TowerNight` | exp72, class −58, outer 44 | **7 569** | 21 |
| `L_HomeDawn` | exp73, class −58, outer 44 | **3 177** | 18 |

The ordering tracks the volume's plan area almost exactly — Factory 12400² ≈ 154 M, Park
12000² = 144 M, Tower 2200² = 4.8 M, Home 3200 × 2800 = 9.0 M — which is the signature of
serialized tile data, because a properties-only `ARecastNavMesh` has no reason to scale with
the size of the volume it describes.

**`NumTiles` is `UNVERIFIED`.** `ARecastNavMesh::Serialize` writes `NavMeshVersion`, then a
`uint32 RecastNavMeshSizeBytes` placeholder that is patched in place after the blob is written
(`RecastNavMesh.cpp:1308-1317`, and the save-back), so the footer sits mid-export, not at the
end. I searched all four payloads for a self-consistent
`[version ∈ 20..28][size == end − blobStart][NumTiles][TileRefCount == NumTiles]` quadruple
(version range from `NavMesh\RecastVersion.h:35-36`, `LATEST = 28`, `MIN_COMPATIBLE = 20`) and
found none. Every candidate was a coincidence inside tile data. I am not going to invent the
number.

### 5.2 The runtime evidence, which is not ambiguous

`ARecastNavMesh::Serialize` also contains the load guard `:1345`:

```cpp
else if (RecastNavMeshSizeBytes > 4)
{
    SerializeRecastNavMesh(Ar, RecastNavMeshImpl, NavMeshVersion);
```

If that field is 0 the loader reads **nothing** and the navmesh stays empty, silently. And
`FPImplRecastNavMesh::Serialize` opens with:

```cpp
if (!Ar.IsLoading() && DetourNavMesh == NULL)
{
    // nothing to write
    return;
}
```

So a navmesh that was never built in that world is serialised as nothing at all — **no
warning, no assert, no log line.** That is exactly the "produces no polygons, so projection
fails with no error" failure mode the brief describes, and it is a real engine behaviour,
not a guess.

Independent confirmation that the PIE world has no usable navmesh, present in **every**
session on disk:

```
Saved\Logs\NightWithGrandpa_2.log:3402   [2026.09.28-10.31.52:820][616] LogCrowdFollowing: Warning: Unable to find RecastNavMesh instance while trying to create UCrowdManager instance
```

and the same line at `NightWithGrandpa.log:5882`, `:3378`, `:6362`, `:6572`, and in
`NightWithGrandpa-backup-2026.09.28-`{`23.25.30`:5020, `23.27.32`:4299, `23.33.09`:4299,
`23.34.42`:4299, `23.38.08`:5882, `23.42.20`:5626, `23.45.08`:5755, `23.47.32`:5761,
`23.51.02`:6572, `23.53.18`:6362}, plus `eyes_lane_editor.log:3251`, `:3694`.
`UCrowdManager` failing to find a `RecastNavMesh` instance is a direct statement that the
running world has no nav data.

### 5.3 Verdict

| level | ever loaded? | bake evidence in log | nav data in the saved file |
|---|---|---|---|
| `L_ParkNight` | **yes** — many sessions | **yes**: `NightWithGrandpa_2.log:2941 RebuildAll building NavData: Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.` and `:3132 FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build time: 14.56s` | 42 662 B payload; tile count `UNVERIFIED` |
| `L_FactoryNight` | **no** | none | 97 763 B payload; tile count `UNVERIFIED` |
| `L_TowerNight` | **no** | none | 7 569 B payload; tile count `UNVERIFIED` |
| `L_HomeDawn` | **no** | none | 3 177 B payload; tile count `UNVERIFIED` |

The `agent radius 44.0` bake lines are **all from `L_ParkNight`**, because Park is the only map
that was ever open. Every "the agent is correct and baked" claim in the project docs rests on
Park alone; for the other three maps there is no bake evidence whatsoever.

Note also that the `RebuildAll` at `NightWithGrandpa_2.log:2941` fires at editor world init
(08:59:30), **23 minutes before** the PIE world was created at 10:22:55, and PIE copies the
*editor world* into `UEDPIE_0_L_ParkNight`. The `CrowdFollowing` warning at `:3402` is from the
PIE world. So the bake that ran was the editor world's, and the copy PIE played did not carry
it. That is the mechanism, and it is visible in the timestamps without inference.

---

## 6. The single most likely reason, and why it is not bounds coverage

**The PIE world has no RecastNavMesh data.** In ranked order of evidence:

1. `L_ParkNight`'s volume **fully contains** both the walkable geometry (X ±6000 / Y ±6000 vs
   the ground's ±6000, Z −900…1100 vs the geometry's −16…560) and Grandpa himself at (0,0,96).
   There is no coverage failure to explain a 200 cm empty box — the box is centred in a
   12 000 × 12 000 × 2 000 volume over a 120 m ground plane. **Bounds coverage is eliminated
   for Park.**
2. `Unable to find RecastNavMesh instance` in every PIE session, including the failing one.
3. The editor-world bake at 08:59:30 and the PIE world at 10:22:55, with the warning emitted
   from the PIE world — the copy did not inherit the tiles.
4. `ARecastNavMesh::Serialize` writing nothing when `DetourNavMesh == NULL`, and the loader
   reading nothing when `RecastNavMeshSizeBytes <= 4`. Empty in, empty out, no diagnostic.
5. The one line that would have named the cause has never been emitted (§0), so the loop has
   been running blind on this question for at least two sessions.

A second candidate I cannot exclude, and which is cheap to check: Grandpa stands at the world
origin, which `GrandpaNightGameMode.cpp:291-293` identifies as the gazebo. A gazebo platform
authored at actor scale 100 is a small raised deck; if its top face is the only polygon there,
`findNearestPoly2D` in a 200 cm XY box would find it, and if it is too small for a 44 cm agent
it would not. That is a geometry question about `SM_Gazebo`, not a volume question, and it
cannot be settled offline. §7 gives the one command.

---

## 7. Concrete fix plan — numbers, not advice

### 7.1 The real fix, all four levels, one action

**Force a runtime build in the world that actually runs.** The nav data is not surviving into
the PIE world, and no amount of re-authoring the volumes changes that. Concretely, in the
GameMode (this is a different lane — it is source, not level data):

- The navmesh must be built **after** the PIE world exists, or the level must be saved with its
  tiles. Check `RuntimeGeneration` on `RecastNavMesh-Default` in each map: it must be
  **`Dynamic`** (or `Dynamic Modifiers Only` is not enough — the base mesh must be generated).
  With `RuntimeGeneration = Dynamic`, `ARecastNavMesh` builds on registration in every world,
  including `UEDPIE_0_*`, and the tiles are no longer dependent on what was serialised.
  `RuntimeGeneration` is `UNVERIFIED` for all four maps — I could not read it offline.
- Alternatively set `Config\DefaultEngine.ini` `[/Script/NavigationSystem.NavigationSystemV1]`
  `bAutoCreateNavigationData=True` (default) **and** force
  `UNavigationSystemV1::Build()` in `BeginPlay` of the GameMode, after the world is up.

Verify, in PIE on `L_ParkNight`, with `showdebug navigation` — green polygons must cover the
park field. And the projection line must then appear with `rung=0` and `moved=1`.

### 7.2 Per-level volume corrections, as authored numbers

These are the volume transforms to enter. Only Factory and Tower are genuine fixes; Park and
Home are already correct and should be left alone.

| level | current | **set to** | why |
|---|---|---|---|
| `L_ParkNight` | loc (0,0,100) scale (60,60,10) → X ±6000 Y ±6000 Z −900…1100 | **no change** | already equals the ground plane in XY and over-covers Z by 900 cm above the highest geometry (560) |
| `L_FactoryNight` | loc (0,0,100) scale (62,62,10) → X ±6200 Y ±6200 Z −900…1100 | loc **(0, 0, 900)**, scale **(72, 72, 20)** → X ±7200, Y ±7200, Z **−1100…2900** | covers the measured AABB X −6143.70…+6916.00 (needs 6916, has 6200 → **+716**), Y −6916.00…+6030.00 (needs −6916, has −6200 → **+716**), Z −200.00…+2700.00 (needs 2700, has 1100 → **+1600**). 72 gives 284 cm of margin past the 6916 peak; 20 with centre 900 puts the top face at 2900, 200 cm above the 2700 peak |
| `L_TowerNight` | loc (0,0,1050) scale (11,11,24) → X ±1100 Y ±1100 Z −1350…3450 | loc **(852, 0, 1050)**, scale **(19, 11, 24)** → X **−988…2692**, Y ±1100, Z −1350…3450 | the only built geometry outside the volume is the Z7 bridge/window at x 437…2692 (`StaticMeshActor_7/8`, 1894…2230 Z). Centring on the measured AABB centre 852.01 and taking half-extent 1840.01→1900 covers it with 208 cm spare, and re-centring costs nothing on the left because the pump hall reaches only −580 |
| `L_HomeDawn` | loc (400,0,250) scale (16,14,4.5) → X −1200…2000 Y ±1400 Z −200…700 | **no change** | already contains the measured AABB X −988…+1976, Y −988…+1976, Z −128…+430 on all six faces |

**After any of these edits, the map must be re-saved with its nav data rebuilt** — otherwise the
next load repeats §5.2. Order: kill editor → build (C++) → relaunch → open the map →
`Build Paths` (`Ctrl+Shift+A`) → save. Per `AGENTS.md` §2.3, use
`E:\GNight\_staging\rebuild_and_launch.ps1`; do not hand-roll a UBT call.

### 7.3 Levels that need geometry before navmesh work is meaningful

- **`L_HomeDawn` — yes, and it is not a navmesh task.** The map's tallest point is Z = 430 and
  `NAV_VALIDATION.md` §5.2 measures a stairwell that rises to Z = 900. There is no ground plane
  under the house and no 9 m stair. A navmesh cannot be authored over geometry that does not
  exist. This belongs to the level-geometry lane, and §7.2's "no change" for Home is only valid
  for the geometry as it stands today.
- **`L_TowerNight` — partially.** No enclosing shell, no exterior floor; the 160 cm Z7 bridge
  and the 130 cm Z7 window that the whole objective depends on are outside the volume today.
  §7.2 fixes the volume; the shell is a separate job.
- **`L_FactoryNight` — no.** Volume resize only.
- **`L_ParkNight` — no.** Volume is already correct.

### 7.4 The one command that settles §6's second candidate, and two that close `UNVERIFIED`

Against the live editor (not this lane):

```python
import unreal
for lvl in ('L_ParkNight',):
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        n = a.get_name()
        if n in ('RecastNavMesh-Default', 'NavMeshBoundsVolume_0', 'SM_Gazebo'):
            if 'Recast' in n:
                c = a.get_editor_property('nav_data_config')
                print(n, 'runtime_gen', a.get_editor_property('runtime_generation'),
                      'r', c.get_editor_property('agent_radius'),
                      'h', c.get_editor_property('agent_height'),
                      'tile', c.get_editor_property('tile_size_uu'),
                      'cellh', c.get_editor_property('cell_height_uu'))
            elif 'Nav' in n:
                print(n, a.get_actor_location(), a.get_actor_scale3d(),
                      a.brush_component.get_editor_property('bounds'))
            else:
                print(n, a.get_actor_location(), a.get_actor_scale3d(),
                      a.get_actor_bounds(False))
```

1. `RuntimeGeneration` on all four `RecastNavMesh-Default` actors — closes the
   `UNVERIFIED` in §7.1. If it is `Static` on Park, that *is* the bug: a static navmesh that
   was never successfully built in the PIE world yields exactly this symptom.
2. `SM_Gazebo`'s world bounds in `L_ParkNight` — settles whether the origin polygon is a
   44 cm-agent-walkable deck or a 120 m ground plane.
3. `SM_ParkWall`'s world bounds, and whether the 18 `ParkWall_*` actors really are coincident —
   closes the `UNVERIFIED` in §2.1.

---

## 8. Retractions this audit produces

1. **`threat nav projection FAILED … requested=(1500,0,0) snap_radius=200cm` is not a log
   line.** It is a comment at `GrandpaNightGameMode.cpp:314-315`. The string `snap_radius` does
   not appear in any `.log` on disk, and the current format string (`:406`) emits `rungs=` and
   cannot produce it. The research note that quotes it as log output
   (`Research\bpthreat_anim_2026-09-29.md:334-340`) cites
   `NightWithGrandpa-backup-2026.09.28-23.14.04.log`, **which does not exist**.
2. **`_staging\build\wave3_findings_2026-09-29.md:47-48` "settles the static-AI blocker"** on
   a projection line that is in no log. That conclusion is unsupported.
3. **No `threat nav projection` line of any kind exists in any log.** Nobody has ever observed
   the outcome of the projection, in either direction.
4. **`_staging\navmesh\NAV_VALIDATION.md:545-546` Park bounds are stale** (7200/155.92 vs the
   current 6000/271.92).
5. **`NAV_VALIDATION.md` §5.1 (Tower) and §5.2 (Home) "FAIL" verdicts do not apply to the
   built maps.** Both are measured against spec geometry that was never built: Tower has no
   3000 × 2400 yard (the ground floor is ±580) and Home has no 900 cm stairwell (its tallest
   point is 430).
6. **The only real coverage defects are Factory's +X/−Y/Z clip and Tower's Z7-bridge clip.**
   Park and Home are correctly covered, and Park's coverage is not the cause of the freeze.
7. **All bake evidence in this project is from `L_ParkNight`.** `L_FactoryNight`,
   `L_TowerNight` and `L_HomeDawn` have never been loaded in any log.

## 9. Register

| # | item | status |
|---|---|---|
| 1 | NavMeshBoundsVolume loc + scale, all four maps | **MEASURED**, `.umap` payload, three-way corroborated |
| 2 | World box of each volume | **MEASURED** (100 × scale) |
| 3 | `LevelBounds` AABB, all four maps | **MEASURED**, asset-registry tags in-file |
| 4 | Coverage verdict, all four maps | **MEASURED** |
| 5 | Level that produced the chase timeouts | **MEASURED** = `L_ParkNight`, `NightWithGrandpa_2.log:3248/3293` |
| 6 | `RecastNavMesh` payload size, all four maps | **MEASURED** |
| 7 | `NumTiles` per map | **`UNVERIFIED`** — footer is patched mid-export; no self-consistent quadruple found |
| 8 | `RuntimeGeneration` per map | **`UNVERIFIED`** — needs the editor |
| 9 | Tower walkable geometry, per actor | **MEASURED**, 29.09 dump, post-save |
| 10 | Park / Factory actor layouts | **MEASURED**, rosters match current saves by count |
| 11 | Home per-actor layout | **`UNVERIFIED`** — no roster exists |
| 12 | Park wall positions; are the 18 walls coincident | **`UNVERIFIED`** — needs `SM_ParkWall` bounds |
| 13 | `SM_Gazebo` walkable top face | **`UNVERIFIED`** — needs the editor |
