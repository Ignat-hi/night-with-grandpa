# L_HomeDawn — AAA art pass, 2026-09-30

**Lane:** L_HomeDawn only. **Owner of exactly four paths:**
`_staging/build/art_pass_home.py`, `Saved/shots/home_aaa_*`, `Saved/dl/home/*`,
`Research/art_pass_home_2026-09-30.md`.

**Headline: the level's most negative finding in this project is stale, and the
one real defect left on it has a documented remedy that had never been run.**

---

## 1. What the home looked like, and why that verdict does not survive contact with the files

The inherited verdict was:

> *"a vast empty checkerboard plane with one wall+window fragment. A shell, not a level."*

It is quoted in `AGENTS.md` §4 as the most negative finding on any level, and a
prior visual lane recorded it after capturing 71 images and **looking at 3**.

I opened the four `gate_homedawn_*` captures. What is actually in them, read with
the `read` tool:

| Shot | File | What is visibly there |
|---|---|---|
| 01 wide interior | `Saved/shots/gate_homedawn_01_wide_interior.png` | An enclosed room: floor, two walls, ceiling. |
| 02 close texture | `Saved/shots/gate_homedawn_02_close_texture.png` | A **multi-pane window with mullions**, daylight through the glass, an open doorway into a further room, a light-bounds wireframe. |
| 03 void check | `Saved/shots/gate_homedawn_03_void_check.png` | A **hanging lightbulb**, an `ORIGIN(0,0)` widget, a doorway with furniture beyond it, a second room. |
| 04 exterior | `Saved/shots/gate_homedawn_04_exterior.png` | An **exterior doorway with an open door leaf**, a wall, a `PlayerStart` gizmo, and the ground plane. |

So: windows, door, door leaf, lightbulb, furniture in an adjacent room, a
player start. That is not "one wall+window fragment", and it is not a shell. It is
a khrushchyovka flat with a vestibule, corridor, kitchen, bathroom, stairwell,
bedroom, main room and courtyard — the zone names are all in the level's own
`TP_*` teleports and `Lamp_*` lights.

**The checkerboard was real, and it was exactly one actor.** The level's own
material census, written by the prior gate, is unambiguous
(`Saved/shots/gate_homedawn_01_wide_interior.txt`):

```
  Home_Walls      -> /Game/Art/LevelMats/M_Home_Walls.M_Home_Walls
  Home_Floor      -> /Game/Art/LevelMats/M_Home_Floor.M_Home_Floor
  ...
  SM_Home_Ground  -> /Engine/EngineMaterials/WorldGridMaterial      <-- the plane
```

**Every one of the 44 actors carried a correct material except `SM_Home_Ground`,
which pointed at the engine's WorldGrid.** That single actor *is* the "vast empty
checkerboard plane". It was never a geometry failure and never a missing-mesh
failure. It was one actor's material slot.

### 1.1 And it is no longer even true

`SM_Home_Ground.uasset` was **re-imported at 2026-09-29 11:46**, and
`L_HomeDawn.umap` was **rewritten at 2026-09-29 21:06** — both *after* the
captures at 09:56 and 10:56 that produced the verdict. Verified by running the
project's own read-only auditor, `_staging/build/checkerboard_diagnosis.py`
(MODE=DRY, no engine), STAGE 1, today:

```
    SM_Home_Ground             slots=1
        [0] GN_Ground_Courtyard      -> /Game/Art/LevelMats/M_Home_Courtyard.M_Home_Courtyard
```

The ground's material is correct on disk right now. **A verdict cannot be
inherited across a 10-hour-old rewrite of the thing being judged.**

### 1.2 A false positive worth recording, because it will bite the next lane

`checkerboard_diagnosis.py` STAGE 2 also prints this, and marks it `!! FAIL`:

```
  L_HomeDawn.umap  OverrideMaterials  : ABSENT
  engine material ref: ['/Engine/EngineMaterials', 'WorldGridMaterial']
```

**This is a false positive and must not be "fixed".** `OverrideMaterials` is
ABSENT, so there is no override to clear. The `WorldGridMaterial` reference is
the engine's *default brush material* on the level's volume actors —
`NavMeshBoundsVolume_Home`, `NavModifier_Well_Null` and `PPV_HomeDawn` (all three
confirmed present in the `.umap`). Every volume in every level in this project
carries it. Deleting it would be vandalism.

---

## 2. The navmesh claim is also stale — HomeDawn bakes

Inherited claim, in `AGENTS.md` §4 and `docs/topic/levels-and-art.md:101`/`:346`:
*"bakes no navmesh"* / *"Recast bounds `[0,0,0,0,0,0]`, zero
`LogNavigationDataBuild` lines"*.

Measured from `Saved/Logs/NightWithGrandpa.log` (9 532 lines, copied to temp
first — the live file is locked by a running editor and `ReadAllLines` throws on
it). The causal chain is unambiguous, three lines, one frame counter:

```
6296: [00.45.04:678][143] Cmd: MAP LOAD FILE=".../L_HomeDawn.umap" ...
6306: [00.45.04:794][143] LogNavigationDataBuild: Display:  RebuildAll building NavData:
        Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.
6327: [00.45.11:675][164] LogNavigationDataBuild: Display:
        FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build time: 6.88s
6354: [00.45.15:678][176] Cmd: MAP LOAD FILE=".../L_ParkNight.umap" ...
```

**6.88 s of tile generation between the HomeDawn load and the Park replacing it.**
A `RecastNavMesh` whose bounds are `[0,0,0,0,0,0]` generates no tiles and
finishes instantly — the Park's own small builds run 6.88 s and 8.88 s while its
heavy ones run 139–419 s, so 6.88 s is real tile work. The level also carries
`NavMeshBoundsVolume_Home` and `RecastNavMesh-Default`.

**Cause:** `bForceRebuildOnLoad=True` was added to
`[/Script/NavigationSystem.NavigationSystemV1]` after that audit was taken. The
audit is measuring a config state the project has since changed. **The HomeDawn
navmesh item in `docs/topic/ai-and-npc.md` §2.5 and `AGENTS.md` §2.4 is closed.**

A `LogCrowdFollowing: Warning: Unable to find RecastNavMesh instance` does appear
at `:6298`, but it fires for the Park at `:6356` too, one frame *before* the mesh
exists. It is load-order noise, not a defect.

---

## 3. The one real defect: a material that admits it is not cloth

```
SM_Home_Curtain  ->  /Game/Art/LevelMats/M_Home_Curtain_PLACEHOLDER
```

The project's own recipe declares the placeholder a lie, in the source:

- `ingest_level_materials.py:619` — *"PLACEHOLDER, NOT FABRIC."*
- `:621` — *"CC0 inside the 196 cannot"*
- `:624` — *"Run with `--allow-fabric` to upgrade to the real Fabric031 2K."*
- `:633` — records `Fabric031_2K-JPG.zip`, 2 048², CC0, as a *known* asset.
- `:2653` — the placeholder builder prints *"This is NOT fabric -- there is no
  textile in the 196."*

The curtain mesh is real, on the level, on the H6 south window, 288×723 cm of
drape (`ingest_level_materials.py:373`). A literal `PLACEHOLDER` ships on the
level **where the night ends**. And the remedy has been sitting behind a flag
nobody passed.

---

## 4. Research and downloads — zero purchases, provenance first

Full register with licences: **`Saved/dl/home/PROVENANCE.txt`**.

| Asset | Source | Licence | Verdict |
|---|---|---|---|
| `Fabric031_2K-JPG.zip` | ambientCG | **CC0 / Public Domain** | **USED** |
| `Fabric017_1K-JPG.zip` | ambientCG | **CC0 / Public Domain** | held, not applied |
| Sketchfab (any) | — | login-walled | **HTTP 401. No login attempted or requested.** |
| `Soviet Apartment Megapack` (3d-model.org) | repack | — | rejected, project's own rule |
| `Soviet Interior Props Vol.1` (itch.io) | promo bundle | not separable per-asset | rejected, recorded not skipped |
| Poliigon | freemium | paid tier | rejected, zero purchase |

ambientCG is the *same* CC0 site the project already uses for `AC_Asphalt002`,
`AC_Concrete002` and `AC_MetalPlates006`, so the licence is already vetted in
`ingest_level_materials.py`.

**Fabric031 — byte-exact, not merely plausible:**

```
download size : 32 527 172 B
project says  : 32 527 172 B   (ingest_level_materials.py:401)
CRC           : all 10 members clean
magic         : 50 4B 03 04  (PK)
```

**The documented zip-member trap, re-verified live on this asset:**
`'_2K-JPG_'` matches **5** members; `'-2K-JPG_'` matches **0**. A wrong-looking
glob that matches nothing is indistinguishable from a failed download.

---

## 5. The script

`_staging/build/art_pass_home.py`. MODE constant at the top, because
`-ExecutePythonScript=` forwards neither argv nor environment reliably.

Contracts encoded, each of which cost a previous lane real time:

1. **`UTextureFactory` has no `srgb` property** (`TextureFactory.h:15-45`). The
   knob is `compression_settings`/`lod_group`, and **LINEAR is enforced on the
   imported `UTexture` afterwards**, because `TC_Grayscale` is *not* in the
   force-off list (`Texture.cpp:772-778`) — a gamma-decoded roughness reads
   crushed and cloth lights wrong.
2. **Never delete to recreate.** `EditorAssetLibrary.delete_asset` leaves the
   object resident and `create_asset` then returns `None`. Existing assets are
   reused and emptied.
3. **A graph empty is verified by counting expressions, never assumed** — the
   previous version printed `"(graph emptied)"` unconditionally and left two
   `TextureSampleParameter2D` nodes per texture in 13 of 18 shipped materials.
4. **`TextureSampleParameter2D`'s coordinate input is `UVs` in 5.8**, not
   `Coordinates` (`ingest_level_materials.py:1339`). The script probes both and
   **prints which one this build accepted**.
5. **Pin names probed and printed**, because a failed connect returns a bare
   `False` with no diagnostic, which reads exactly like "the build did not apply".
6. **Every connect is followed by a read-back** of the material property.
7. **ambientCG ships NormalDX** — already DirectX convention, **unflipped**.
8. **No mesh is imported.** Fabric is a tiling texture on existing authored
   geometry, so the project's #1 trap
   (`Research/ground_checkerboard_root_cause.md:9-12`, a mesh-scale trap) is not
   reachable from this pass. Nothing was scaled, divided, or normalised.

### 5.1 The verifier, and its fault test

`author_audio_zones.py` put its success counter inside the failure branch, so
four working graphs reported four failures. A verifier never seen to fail is not
a verifier. So `verify()` is a pure function over observed state returning a list
of strings, it touches no counter, and it is **executed against five cases with
five different correct answers** before it is trusted with the real state:

```
  ok  all good, no fault                     -> 0 failure(s)
  ok  one material missing                   -> 1 failure(s)
  ok  slot still on the placeholder          -> 1 failure(s)
  ok  textures failed                        -> 1 failure(s)
  ok  fault injected on top of good state    -> 1 failure(s)
```

A fixed count, or a counter in the wrong branch, cannot return `0,1,1,1,1`. If
the self-test fails, the script exits 1 **and says the exit code cannot be
trusted** — it does not fall through to a verdict.

**Exit code is decided by `len(FAILURES)` and nothing else.**

---

## 6. Results — the engine half did not run, and here is exactly why

**`MODE=REAL` was never executed. The curtain is still on the placeholder.**
Nothing in this pass changed the level, and no capture was taken.

The mandatory lock was held for the whole window. Measured, not assumed:

| t | lock | holder PID 196280 | log last written |
|---|---|---|---|
| 08:08 | taken (`CreationTime` == `LastWriteTime` — never refreshed) | — | — |
| 08:19 | held | alive | 08:01:56 |
| 08:29 | held | alive | 08:01:56 |
| 08:41 | held | alive | 08:01:56 |

I waited **~20 minutes** across three bounded attempts (400 s + 480 s + 300 s)
and the lock was never released. The holder looked unhealthy — a commandlet
running 12+ minutes with no log output since 08:01:56, i.e. before it even
started — **but a lock that looks stale is still another lane's lock**, and
`AGENTS.md` §2.1 rule 4 records that concurrent editor access has already
destroyed work in this project twice. Breaking it was not my call to make, so I
did not make it.

### 6.1 What the DRY run does prove, and how

DRY was made to fail honestly rather than pass vacuously. An earlier revision
exited 0 having inspected no engine state at all, which is precisely the
"green automation run is a statement about the tests that were found" trap of
`AGENTS.md` §3 trap 5. It now reads the **real on-disk state** out of the
`.uasset` name table — the same technique `checkerboard_diagnosis.py` uses, and
necessary because `ObjectTools.get_properties` returns null for every
object-REFERENCE value through the MCP bridge:

```
  python _staging\build\art_pass_home.py     ->  exit 1

  E:\GNight\Content\Art\Home\SM_Home_Curtain.uasset  (86908 bytes)
  slot 0 material : M_Home_Curtain_PLACEHOLDER
  VERDICT  FAILED -- 1 failure(s)
```

So the defect is **confirmed on disk today, from a command anyone can re-run**,
and the script that fixes it exits non-zero until it is actually fixed. When the
lock next frees, one command completes the pass:

```powershell
# kill -> run -> read the log
UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject `
  -ExecutePythonScript=E:\GNight\_staging\build\art_pass_home.py
# then set MODE = "REAL" in the file
```

---

## 7. Honest list of what I could not do

- **The fix itself is not applied.** `SM_Home_Curtain` still wears
  `M_Home_Curtain_PLACEHOLDER`. The asset is downloaded and verified, the script
  is written and tested, the lock was unavailable for ~20 minutes. Everything
  is staged; nothing is shipped.
- **No renders at all.** Not the curtain fix, and not the *re-verification of
  the level that everyone has been quoting as empty*. The two claims I refute
  here are refuted from binaries and logs, which is strong — but per `AGENTS.md`
  §4.1 a render is the only claim about a screen, and I did not take one. **The
  first thing the next lane with the lock should do is capture `L_HomeDawn` fresh
  and look at it**, because both the "empty checkerboard plane" verdict and the
  "no navmesh" verdict are now suspect and only a current render settles it.
- **No AAA dressing pass.** The flat is architecturally complete and correctly
  materialled but visually bare — no rug, no pictures, no dishes, no books. That
  is the real remaining gap and it is a *content* job, not a material job.
- **Fabric017 is downloaded but unapplied.** Substituting an asset the project
  did not name would be worse than the labelled placeholder it replaces, so it
  stays as a recorded option.
- **The `SM_Home_Ground_W3.uasset` orphan** (1 375 B, no material slot record, a
  stub from a 09:31 import attempt) is still on disk. Nothing references it, so
  it is dead weight rather than a rendering defect — and deleting content is an
  owner's call, so I left it and am reporting it.
- **I did not fix the two stale claims in the docs**, because
  `AGENTS.md`/`docs/topic/` are not mine to write. They need an owner to move
  "bakes no navmesh" (§2) and the "empty checkerboard plane" verdict (§1) into
  `known-false-claims.md` with the evidence above.
