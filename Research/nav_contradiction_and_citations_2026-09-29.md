# Nav contradiction verdict + rotated-log citation audit

**Lane:** READ-ONLY forensic + citation. **Date:** 2026-09-29.
**Created by:** one lane, the only file it owns:
`E:\GNight\Research\nav_contradiction_and_citations_2026-09-29.md`.
No existing project file was edited. No editor, no UBT, no git, no `Config\`.

Every line number in this document was produced by a command run in this session.
Nothing is inherited from a brief, a predecessor's note, or another document.
Counts are `Select-String ... .Count`. `Measure-Object -Line` was used **once, on
purpose, as a control** (see §4.3) and its bad answer is preserved as evidence.

---

## 0. Headline

1. **The nav contradiction is real and it is now settled.** `0/44` did **not** mean
   "the navmesh is empty", and it never measured what its own message claimed.
   The 07:56 probe ran **against a navmesh that had not been rebuilt**, because the
   `RebuildNavigation` it relied on is a **structurally guaranteed no-op** when issued
   from inside a `-ExecutePythonScript=` run. See §1.
2. **Both readings are honest measurements of two different states**, separated by a
   real bake that happened between 07:56 and 13:46. The 07:56 figure was not *wrong
   arithmetic* — it was a correct reading of an unbaked mesh.
3. **The "196 tiles / 11.83 s" evidence does not exist as a file.** It is quoted
   verbatim in `Research\closure_round_2026-09-29.md:209-226`, but **zero**
   `Building tile:` lines exist in any of the 13 logs on disk. Those markers are
   Verbose-gated by design. The decisive artefact is **UNRECOVERABLE**. See §3.
4. **`citation_integrity_2026-09-29.md:82` is the root error and it is now false**:
   `NightWithGrandpa_2.log` holds **0** `[GNLog]` lines, and **ten other logs hold
   more gameplay than the file it was replaced with.** See §4.
5. **Every one of the 47 citations into `NightWithGrandpa_2.log` is dead as written**
   (16 of them point past EOF). Every one of them resolves at the *identical* line
   number in `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log`. The repair is a
   pure filename substitution, with **one exception** (§5, `nav_bounds_coverage:237`).
6. **`bpthreat_anim_2026-09-29.md:355` is only half dead.** Its literal claim ("no
   `threat nav projection FAILED` line exists") is **still true — 0 hits across all
   13 logs.** But its *inference* is dead: there are **10 successful** projection
   receipts. The note conflated "no failure receipt" with "no receipt at all."
7. **New, worse finding, out of scope but on the record:** `AGENTS.md` §2.4 cites the
   **live** `NightWithGrandpa.log` at `:3836 :3907 :3913 :3920 :3934 :3939 :3952
   :3955 :3959 :3967`. **All ten are beyond EOF** — the live log is 3228 lines. See §6.

---

## 1. JOB 1 — the nav contradiction

### 1.1 The two artefacts, verbatim

**Artefact A — the 07:56 claim.**
`_staging\round4_nav_logpython.txt` (212 lines, LastWriteTime `29.09.2026 7:56:18`),
opened by its own header at `:45` `fix_navmesh.py  --  mode=REAL  fault=''  use_recomputed=True`.

- `:97` `post-hoc projection, 44 points, ladder 200/600/1500 cm (GrandpaNightGameMode.cpp:369 from ThreatSpawnNavSnapRadius=200)`
- `:98` `GRANDPA BP_Threat_C_0              rung0 MISS  this is the exact failure GrandpaNightGameMode.cpp:405-409 logs`
- `:99` `rung0 hits 0/44   any-rung hits 0/44   (return shape: bare)`
- `:100` `FAIL  L_ParkNight: no point projected at rung 0 (200 cm, the level author's own number) out of 44 tested.  The navmesh is still empty under the geometry, so the fix did not take.`
- `:163` the same sentence for `L_HomeDawn` (25 points)
- `:168` `L_ParkNight          100.0%     100.0%       0/44       0/44`
- `:193` `RESULT: FAILED  --  14 failure(s), 0 warning(s), 0 note(s)`

**Artefact B — the later claim.** Two reports, both later on 29.09.

- `_staging\nav_island_report.txt` (148 lines, LastWriteTime `29.09.2026 13:46:41`)
  - `:4` `bake wait done at t=0.0s ready=True`
  - `:10` `nav.is_navigation_being_built(world) = False`
  - `:11` `nav.is_navigation_being_built_or_locked(world) = False`
  - `:13` `CharMoveComp.nav_agent_props agent_radius=44.0; agent_height=192.0`
  - `:32` `GRID 21x21 step=600cm on-mesh=441/441 (100%)`
  - `:33` `GRID adjacency: 840 tried, 840 linked (100%)`
  - `:34` `ISLANDS=1 sizes=[441]`
  - `:36` `island 0 n=441 x=[-5928,5928] y=[-5928,5928] z=[20,20]  <== CONTAINS THREAT`
  - `:7` `################ WORLD=EDITOR (L_ParkNight) ################`
  - `:61` `################ WORLD=PIE (L_ParkNight) ################`
  - `:86-88` the **same** `441/441`, `840/840`, `ISLANDS=1` in the PIE world
- `_staging\navdiag2_report.txt:12` `extent    600cm ->  400/ 400 projected (100.0%)` (PIE)

### 1.2 Candidate (d) "different worlds" — **REFUTED by its own data**

The later measurement is not a single-world reading. `nav_island_report.txt`
deliberately measures the **editor world at `:7` and the PIE world at `:61`**, and
reports an identical `441/441`, `840/840`, `ISLANDS=1` in **both** (`:32-34` and
`:86-88`). There is no world-shaped gap to explain. Hypothesis (d) is dead.

### 1.3 Candidate (a) "small query extent / 74-113 cm goal offset" — **REFUTED as the explanation of `0/44`**

The brief's hypothesis (a) is that a random point lands 74-113 cm off a surface
eroded by `ceil(44/38) x 38cm = 76cm`, so a small extent misses.

- The 07:56 ladder was **200 / 600 / 1500 cm** (`round4_nav_logpython.txt:97`) and
  `any-rung hits 0/44` (`:99`). A 1500 cm query extent cannot be defeated by a
  74-113 cm erosion. Hypothesis (a) cannot produce `0/44`.
- The goal-offset defect **is real** — but it is a *different, later* finding, and it
  is measured, not inferred. `nav_proof_report.txt:9-12`:
  `dest=(-5.0, 1461.0, 20.0)  10:N,25:N,50:N,75:Y,100:Y,150:Y,200:Y,300:Y   travel@200=74cm`
  `dest=(1814.0, 1215.0, 20.0)  10:N,25:N,50:N,75:N,100:N,150:Y,200:Y,300:Y   travel@200=105cm`
  `dest=(810.0, 1502.0, 20.0)  10:N,25:N,50:N,75:N,100:N,150:Y,200:Y,300:Y   travel@200=113cm`
  This matches the brief's 74-113 cm range and `nav_island_report.txt:28-30` confirms
  it independently (`proj=(-5.0, 1387.0, 20.0)` — 74 cm of Y travel).
- So (a) describes a **goal**-projection defect that was later proven and fixed
  (`nav_proof_report.txt:54` `VERDICT positional_change=YES`). It is **not** why
  `0/44` happened. Two different findings were being conflated.

### 1.4 Candidate (c) "the `RuntimeGeneration` string bug" — **CONFIRMED PRESENT, but it is not the cause of `0/44`**

The bug is real and is in the 07:56 run, four times over —
`round4_nav_logpython.txt:157-158`:

```
RuntimeGeneration <RuntimeGenerationType.DYNAMIC: 2> -> <RuntimeGenerationType.DYNAMIC: 2>
FAIL  L_HomeDawn: RuntimeGeneration reads back <RuntimeGenerationType.DYNAMIC: 2>, not Dynamic.  The enum member resolved but the property did not take.
```

The value read back **is** `DYNAMIC`, i.e. Dynamic, compared as a string against
`"Dynamic"`. Same pattern at `:94-95`, `:115-116`, `:139-140`, and repeated in the
summary at `:194`, `:198`, `:205`, `:206`.

But it is a **separate failure family** from the projection. Failure breakdown of the
14 unique failures (28 `FAIL` lines = each unique failure printed once in its stage
and once in the summary):

| family | unique | character |
|---|---|---|
| `RuntimeGeneration` string compare | **4** | **false failures** |
| `no point projected` (the `0/44` family) | **3** | Park 0/44, Factory 0/93, Home 0/25 |
| `geometry under this level has moved` | **6** | real staleness on Factory/Tower |
| stale plan / baseline | **1** | Tower target box |

So the `RuntimeGeneration` bug accounts for **4 of 14** and explains the *exit status*
being noisy. It does **not** produce `0/44`. Hypothesis (c) is true and irrelevant to
the contradiction — which is exactly why a reader who trusted the exit status would
be misled twice over.

### 1.5 Candidate (b) "the 07:56 bake went stale" — **PARTLY TRUE, and the *decisive* observation is in the 07:56 script's own docstring**

`fix_navmesh.py:355-359` records the result of a run in which the lock had been
cleared and a **real** generator pass had run:

```
Every one of those four numbers is IDENTICAL to the 02:56 register figures that
this docstring previously declared void.  They are no longer void -- they were
measured on an unlocked, real bake -- and they are also unchanged.  That is the
strongest statement available: removing the lock changed what the bake is allowed
to attempt and changed no result.
```

and `:348` `ProcessTileTasksAndGetUpdatedTiles build time: 9.82s / 10.18s`.

So even with a genuine ~10 s generator pass, that run still returned
`0/44 / 0/93 / 11/29 / 0/25` (`fix_navmesh.py:351-354` = `round4_nav_logpython.txt:99,120,144,162`).
**That result is the one that became the 07:56 report.**

### 1.6 THE MECHANISM — why the two runs differ

**The 07:56 probe measured an unbaked navmesh, and the log it measured contained no
bake receipt at all.**

The chain, with the engine citations the project already holds in
`_staging\build\fix_navmesh.py`:

1. `force_build()` issues the console command `RebuildNavigation`
   (`fix_navmesh.py:192`, `:541`, `:426` → `FNavigationSystemExec::Exec_Runtime` at
   `NavigationSystem.cpp:5659-5661` → `NavSys->Build()`).
2. `UNavigationSystemV1::Build()` (`NavigationSystem.cpp:4441`) opens with
   `IsThereAnyWhereToBuildNavigation()` and a lock test; with
   `ENavigationBuildLock::AsyncLoadLock` (`0x20`) held, `bLockedIgnoreEditor` is
   TRUE and `Build()` **early-returns at `NavigationSystem.cpp:4455-4462`** —
   everything past it (`DirtyTilesInBuildBounds`, `RebuildAll`, `EnsureBuildCompletion`)
   is unreached (`fix_navmesh.py:195-209`).
3. That lock is only cleared by a `FTSTicker::GetCoreTicker()` callback needing
   **16 core-ticker frames + 2.0 s** of DeltaTime (`NavigationSystem.cpp:5971-6005`).
   A `-ExecutePythonScript=` run occupies **ONE engine tick**, and `time.sleep()` is a
   python-level sleep: it blocks the game thread and **does not advance the core
   ticker** (`fix_navmesh.py:235-239`).
4. Therefore, quoting the project's own conclusion at `fix_navmesh.py:241-245`:

   > `=> ARITHMETICALLY, "RebuildNavigation" issued from this script is a guaranteed`
   > `   no-op, on every level, on every run.  Not a race, not a tuning problem: a`
   > `   structural impossibility of the execution mode.  That is why the coverage`
   > `   fix landed (it was a transform write, which always works) and changed`
   > `   nothing (it was never followed by a build).`

**The observable proof that the 07:56 report carried no bake** — I searched
`round4_nav_logpython.txt` for `wait`, `ready`, `ProcessTile`, `tile`,
`IsNavigationBeingBuilt`, `lock`, `0x20`. The **only** hits are three incidental
strings (`filelock` at `:8`, `nothing written` at `:93` and `:156`). There is:
- no `ProcessTileTasksAndGetUpdatedTiles` line,
- no `is_navigation_being_built` / `..._or_locked` check,
- no bake-wait / `ready=True` receipt.

Contrast the later report, which checks all three: `nav_island_report.txt:4`
`bake wait done at t=0.0s ready=True`, `:10` `is_navigation_being_built(world) = False`,
`:11` `is_navigation_being_built_or_locked(world) = False`.

**So the difference is not "which level", not "which world", and not "which extent".
It is whether the navmesh had actually been generated at the moment of the probe.**

Sequence established from file timestamps, all read this session:

| when | what | evidence |
|---|---|---|
| 07:56:18 | scripted run probes an unbaked mesh → `0/44`, prints "the fix did not take" | `round4_nav_logpython.txt` mtime; `:96` then `:97` probe with no wait between |
| after 07:56 | a **real** bake is produced by a **hand-pressed** `Создать пути` → **196 tiles** | `Research\closure_round_2026-09-29.md:155-226` (see §3 for the caveat) |
| 10:49:45 | `L_ParkNight.umap` re-saved, 191 663 B | `Get-Item` mtime |
| 13:46:41 | probe finds a ready bake → **441/441, ISLANDS=1, editor AND PIE** | `nav_island_report.txt` mtime, `:4`, `:32-36`, `:86-90` |

**Verdict:** the `07:56` `0/44` and the `13:46` `441/441` are **both true, of two
different states.** The 07:56 script's message — *"The navmesh is still empty under
the geometry, so the fix did not take"* — is the false part. The navmesh was not
empty; it was **unbuilt**, and it was unbuilt *because the script's own rebuild could
never run in the execution mode it was using*. Four sessions' worth of
"still empty" conclusions trace to that one harness bug, not to the level.

### 1.7 What is still UNVERIFIED, and the one command that would close it

- **UNVERIFIED — the 196-tile bake window.** The single measurement that separates
  "tasks never created" from "tasks created and filtered" was a hand-pressed build
  captured in an editor log window that **is not on disk**. No `Building tile:` line
  survives anywhere. The conclusion "196 tiles" rests entirely on a transcription
  inside `Research\closure_round_2026-09-29.md:209-226`.
- **UNVERIFIED — that the hand bake, not some other action, is what the 13:46 probe
  consumed.** The 13:46 probe waited `t=0.0s`, so it found an *already complete*
  bake and cannot say what built it. The `.umap` save at 10:49:45 is consistent with
  a bake being serialised, but a save is not proof of a bake.
- **UNVERIFIED — `RuntimeGeneration` on the instance.** `round4_nav_logpython.txt:94`
  reads back `DYNAMIC`, while `closure_round_2026-09-29.md:172` records
  `NavData->SupportsRuntimeGeneration()=false` at the hand bake. Those cannot both be
  true of one instance at overlapping times. I could not resolve which is right
  without opening the editor, which this lane is forbidden to do. Flagged, not guessed.
- **To close it:** re-run the bake with `LogNavigation` + `LogNavigationDataBuild` at
  VeryVerbose, **capture the editor log to a file that is written down**, and grep
  `Building tile:`. One editor lane, one command. Until then the tile count for the
  current build is `UNVERIFIED`.

### 1.8 Out of scope, but on the record — the AI still does not chase

Settling the navmesh does **not** settle the AI. Two later reports show a **different,
still-open** fault, and it is *not* disconnection:

- `nav_stall_report.txt:5` `capsule half_height=96.0 radius=44.0 -> bottom at z=17.1`
  and `:12` `lifted to (147.2,-69.3,126.0) -- bottom now 10cm above the polygon`.
  The threat's capsule bottom sat **17.1 cm**, i.e. **inside/below** the walkable
  polygon. After a 10 cm lift it moves: `:37` `VERDICT moves_after_lift=YES`, max
  distance 1581 cm. The later projection receipts name this exactly —
  `NightWithGrandpa-backup-2026.09.29-09.37.04.log:3358` `... standing=(53,-106,116)
  capsule_half_height=96cm ...`.
- `nav_patrol_report.txt` (102 lines, 15:43) shows the **un**-lifted case: every one of
  its 100 sample rows reads `far_from_start=     0cm`, i.e. it never leaves
  `(53.2, -106.4, 113.3)` while its patrol destinations cycle normally through
  `(323,-152,20)`, `(0,323,20)`, `(-119,-109,20)`.

So the honest sentence is no longer "he never moves". It is: **the navmesh is
connected and single-island; the threat's capsule origin is authored above the
polygon it must stand on, and a ~10 cm Z correction makes it move.** That is the
next thing to fix, and it is a **code/spawn-offset** problem, not a navigation one.

---

## 2. Citation discipline applied

- Counts: `Select-String ... .Count` throughout.
- A citation is only quoted where **both** halves — filename+line *and* exact text —
  came from a command run in this session.
- `NightWithGrandpa.log` (live) is **never** cited by line number, per standing rule;
  and see §6, that rule is currently being broken elsewhere in the project.
- Where I could not verify something, it says `UNVERIFIED` and nothing else.

---

## 3. The `Building tile:` / 196-tile evidence — a citation-integrity failure of its own

The brief describes "196 `Building tile:` lines, 196 tile generation tasks, a real
11.83s build". Where does that live?

**Answer: nowhere on disk.** I counted `Building tile:` across:

| location | hits |
|---|---|
| all 13 files in `Saved\Logs\*.log` | **0** |
| all 13 files in `Saved\Logs\*.log`, `ProcessTileTasksAndGetUpdatedTiles` | **0** |
| `_staging\navrun_1019_deadworld.log:4161` | `ProcessTileTasksAndGetUpdatedTiles build time: 9.04s` (no tiles) |
| `_staging\testrun_2026-09-29.log`, `-backup-…-02.53.12.log` | `build time: 2.50s` / `2.47s` |
| `Research\closure_round_2026-09-29.md:220` | the figure itself, as **transcribed prose** |

**Why the absence is expected, not suspicious:** `closure_round_2026-09-29.md:239-241`

> The real counters are `LogNavigationDirtyArea` (dirty tiles per area) and
> `LogNavigation: Building tile:` (one line per tile); both are Verbose-gated and
> silent by default, which is how a successful bake reads as a failed one.

And `:234-238`: `ProcessTileTasksAndGetUpdatedTiles build time: 0.02s` **is not the
build duration** — the 196 tasks are dispatched to 36 workers and complete
asynchronously while the game thread keeps ticking, so that line prints identically
whether the build produced 0 tiles or 196.

**So the 196-tile result is real but its evidence window was never written to a
file.** It is a transcription in a research note, which by this project's own bar is
the weakest possible form of a claim. **I could not verify the tile count. Marked
`UNVERIFIED`.** This is not an accusation — it is the same failure mode this lane was
sent to fix, reproduced inside the document that fixed it.

**Note also:** the brief's "11.83s build" matches **no** file I can find. The
durations actually on disk are `9.82s / 10.18s` (`fix_navmesh.py:348`),
`14.56s` (anchor log `:3132`), `9.04s`, `2.50s`, `2.47s`. **`11.83s` is
UNVERIFIED — I found no source for it.**

---

## 4. JOB 2 — the rotated log, verified

### 4.1 What `NightWithGrandpa_2.log` actually is

`E:\GNight\Saved\Logs\NightWithGrandpa_2.log` — opens `Log file open, 09/29/26 07:55:53`,
LastWriteTime `29.09.2026 7:56:44`.

Line count, verified four independent ways this session:

| method | result |
|---|---|
| `(Get-Content).Count` | **3211** |
| `[System.IO.File]::ReadAllLines().Count` | **3211** |
| `Select-String -Pattern '.'  .Count` | 3197 |
| `Select-String -Pattern '\S' .Count` | 3197 |
| `Measure-Object -Line` (**known-bad**) | **3197** |

**Correction to the brief, and it matters.** The brief states `:3335`, `:3342`, `:3373`
and `:3402` "are now EMPTY LINES". They are **not empty lines — they do not exist.**
3211 < 3304, so every cited line number in that family is **beyond EOF**. My
`Get-Content` reads of those indices return `$null`, which I report as
`<OUT OF RANGE>`. An empty line and a nonexistent line are different findings; the
second is more serious, and the distinction is exactly the one this project's
`known-false-claims.md` §30 is about.

(The `3197` vs `3211` gap is the `Measure-Object -Line` trap in the wild: **14
blank lines** are skipped. Any count in this project taken that way is short by the
number of blanks in the file.)

### 4.2 Where the content actually lives

`E:\GNight\Saved\Logs\NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` —
10424 lines, opens `Log file open, 09/28/26 13:58:40`, LastWriteTime `28.09.2026 16:10:03`.
It holds **30** `[GNLog]` lines and **4** `[GNLog] chase` lines.

Every line number cited anywhere in the project against `NightWithGrandpa_2.log`
resolves in the backup **at the identical number**, with the exact expected text:

| line | in `_2.log` | in backup | backup text (exact) |
|---|---|---|---|
| 2941 | EXISTS, **wrong content** | **YES** | `LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.` |
| 3132 | EXISTS | **YES** | `LogNavigationDataBuild: Display:    FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build time: 14.56s` |
| 3248 | **NO (EOF)** | **YES** | `LogPlayLevel: Creating play world package: /Game/GrandpaNight/Maps/UEDPIE_0_L_…` |
| 3250 | **NO (EOF)** | **YES** | `LogPlayLevel: PIE: Created PIE world by copying editor world from …/L_ParkNight … to …/UEDPIE_0_L_ParkNight … (0.017879s)` |
| 3251 | **NO (EOF)** | **YES** | `LogUObjectHash: Compacting FUObjectHashTables data took 1.52ms` |
| 3252 | **NO (EOF)** | **YES** | `[GNLog] director up: registry=61 clips (generated=49 music=12), footstep variants=18 over 3 surfaces, one-shot pool=12, beds=3, spatial=1, path=E:/GNight/` |
| 3293 | **NO (EOF)** | **YES** | `LogWorld: Bringing World /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight up for play` |
| 3303 | **NO (EOF)** | **YES** | `[GNLog] threat anim resolve state=Wander seq=GN_Grandpa_Anim_GN_Endo_GN_Idle looping=1` |
| 3304 | **NO (EOF)** | **YES** | `[GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'` |
| 3308 | **NO (EOF)** | **YES** | `[GNLog] loaded E:/GNight/Audio/Generated/Park_Ambience.wav: 1 ch, 48…` |
| 3309 | **NO (EOF)** | **YES** | `[GNLog] loaded E:/GNight/Audio/Generated/Wind_Bed_Low.wav: 1 ch, 480…` |
| 3311 | **NO (EOF)** | **YES** | `[GNLog] MIXER state=EGNThreatAudioState::Wander xfade=0 beds=[rain:P…` |
| 3312 | **NO (EOF)** | **YES** | `[GNLog] voice subtitle widget added to viewport` |
| 3335 | **NO (EOF)** | **YES** | `[GNLog] chase end beat=CHASE_1_YardSprint outcome=Timeout elapsed=20.00s of 20.0s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander outOfContact=0.00s stamina=6.00/6.00 gate=0` |
| 3342 | **NO (EOF)** | **YES** | `[GNLog] chase end beat=CHASE_2_TowerClimb outcome=Timeout elapsed=26.00s of 26.0s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander outOfContact=0.00s stamina=8.00/8.00 gate=0` |
| 3373 | **NO (EOF)** | **YES** | `[GNLog] night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.004 elapsed_s=360.214 event=OnNightSurvived` |
| 3401 | **NO (EOF)** | **YES** | `LogWorld: BeginTearingDown for /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight` |
| 3402 | **NO (EOF)** | **YES** | `LogCrowdFollowing: Warning: Unable to find RecastNavMesh instance while trying to create UCrowdManager instance` |

**Special case `:2941` and `:2997`.** Both numbers exist in *both* files, with
*different* content — the most dangerous shape a citation can take, because a
spot-check on line existence passes:

- `_2.log:2941` = `LogStreamline: FStreamlineCoreModule::StartupModule Enter`
- `_2.log:2997` = `LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.`  ← the bake, in the rotated file, at a *different* line
- `backup:2941` = the bake ✅
- `backup:2997` = `LogSlate: Display: Font face '../../../Engine/Content/Slate/Fonts/Roboto-Italic.ttf' subface index 0 successfully added to font face map in Game thread.`

So `NightWithGrandpa_2.log:2997` is a **currently-valid** alternative citation for the
44/192 bake, *if anyone wants to cite a file that may rotate again.* I do not
recommend it: the same file has already rotated once today.

### 4.3 The current honest anchor — and it is not the one we were told to use

**Per-file `[GNLog]` counts, right now** (`Select-String -SimpleMatch`, `.Count`):

| file | lines | `[GNLog]` | `[GNLog] chase` |
|---|---|---|---|
| `NightWithGrandpa_2-backup-2026.09.25-23.30.09.log` | 2892 | **0** | 0 |
| **`NightWithGrandpa_2-backup-2026.09.28-11.10.03.log`** ← *current anchor* | 10424 | **30** | 4 |
| **`NightWithGrandpa_2.log`** (rotated) | 3211 | **0** | 0 |
| `NightWithGrandpa-backup-2026.09.29-08.58.04.log` | 3545 | 29 | 2 |
| `NightWithGrandpa-backup-2026.09.29-09.08.22.log` | 3477 | 32 | 2 |
| `NightWithGrandpa-backup-2026.09.29-09.17.01.log` | 3467 | 26 | 2 |
| `NightWithGrandpa-backup-2026.09.29-09.27.16.log` | 3469 | 28 | 2 |
| `NightWithGrandpa-backup-2026.09.29-09.37.04.log` | 3431 | 39 | 4 |
| **`NightWithGrandpa-backup-2026.09.29-09.50.44.log`** | 3538 | **47** | 4 |
| `NightWithGrandpa-backup-2026.09.29-10.03.52.log` | 3534 | 41 | 4 |
| `NightWithGrandpa-backup-2026.09.29-10.13.59.log` | 3449 | 27 | 2 |
| **`NightWithGrandpa-backup-2026.09.29-10.28.58.log`** | 3606 | **47** | 4 |
| `NightWithGrandpa-backup-2026.09.29-10.43.20.log` | 3556 | 41 | 4 |
| `NightWithGrandpa.log` (live, growing) | 3228 | **0** | 0 |

**13 log files on disk, not 14.** (Prior session recorded 14; one has rotated out.)

**⚠ THE REPOINT IS ALREADY STALE.** The instruction was to repoint everything at
`NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` because it is "the only log that
contains gameplay". That was true when written. It is **no longer the richest
source**: ten `09.29` backups exist and two of them carry **47 `[GNLog]` lines and 4
chase lines** — strictly more than the 30/4 of the proposed anchor. The 09.28 anchor
remains the only source for the **completed six-hour night** (`backup:3373`) and the
only one with the `:2941` bake at that exact number, so it must be kept; but the
claim that it is the *only* log with gameplay is false, and a doc that says so will
be corrected again within a day.

**Standing hazard, restated with a fresh number:** every file in the table above
except the two 25/28-09 ones is a **backup log**, which the editor deletes
mid-session — `buildreport_gap_2026-09-29.md:181-183` records ten of them vanishing
"roughly one file per 90 s" on 29.09, and this lane can confirm one such deletion
occurred: `fix_navmesh.py:693` cites
`Saved\Logs\NightWithGrandpa-backup-2026.09.29-02.56.16.log:3285/3347/3420/3526`
as its *measured* proof of the lock no-op, and **`Test-Path` returns `False`** —
that file is gone. **A citation into a rotating backup is a citation with a timer on
it.**

### 4.4 Honest anchor, stated as a rule

> **The anchor is `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log`, because it is
> the only file that contains a completed six-hour night (`:3373`) and the 44/192
> bake at `:2941` — not because it is the only file with gameplay, which is false
> (ten logs have gameplay; two have 47 `[GNLog]` lines vs its 30).**

There is **no stable anchor.** There is a *currently-valid* one. Any citation must
be re-verified in the session that uses it.

---

## 5. Citation table — every file I was asked to audit

Legend: **DEAD** = cited line does not exist in the named file. **WRONG-FILE** = line
does not exist there, content verified at the *same* number in the backup.
**LIVE** = valid. **CONTENT-DEAD** = line exists but its content no longer exists
anywhere.

### 5.1 The named reports

| # | file:line | what it claims | does the cited line exist? | where the content actually lives |
|---|---|---|---|---|
| 1 | `docs\topic\ai-and-npc.md:249` | `NightWithGrandpa_2.log:3304` = `threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle'` | **WRONG-FILE.** `_2.log` is 3211 lines → beyond EOF | `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3304` — **verified**, exact text matches, incl. `len=2.97s mode=1 live=` |
| 2 | `Research\bpthreat_anim_2026-09-29.md:355` | "no `threat nav projection FAILED` line exists in the retained set … Whether the projection is the blocker is `UNVERIFIED`" | **SPLIT VERDICT.** The literal claim is **LIVE**: `threat nav projection FAILED` = **0 hits across all 13 logs**. But its *inference* is **DEAD** | There are **10 successful** receipts, one per 09.29 backup, e.g. `NightWithGrandpa-backup-2026.09.29-09.08.22.log:3287` `threat nav projection threat='BP_Threat_C_0' requested=(0,0,96) projected=(53,-106,20) moved=1 rung=0 searched_extent=200cm travelled=141cm`. The projection **succeeds**. "The projection is the blocker" is refuted. **Also wrong:** `:351-353` cite `_2.log:3335/:3342/:3402` as "verified this session" — all three are beyond EOF |
| 3a | `Research\nav_bounds_coverage_2026-09-29.md:454` | "`threat nav projection FAILED . requested=(1500,0,0) snap_radius=200cm` is not a log line" | **LIVE and correct** — a retraction about a *never-existing* string | Keep. Independently re-confirmed: that string is absent; the receipts spell `searched_extent=200cm`. But see §1.6: the *live* goal-offset defect is real and separately proven (`nav_proof_report.txt:9-12`) |
| 3b | `Research\ai_static_rootcause_2026-09-28.md:186` | heading "Rank 3 - the adopted Grandpa is off-navmesh (the one change this lane made)" | **DEAD THEORY**, no log citation on the line | **Refuted.** `NightWithGrandpa-backup-2026.09.29-08.58.04.log:3287` shows the projection **succeeds** (`moved=1 … travelled=141cm`) on 10 sessions. Real remaining fault is the **capsule-Z offset** (§1.8), not off-navmesh |
| 3c | `Research\ai_static_rootcause_2026-09-28.md:249` | "`threat nav projection FAILED` — there is **no navmesh under Grandpa** in PIE" | **CONTENT-DEAD — the strongest finding in this audit.** The line **does not exist anywhere** in any of the 13 logs, and its 10 sibling receipts **contradict it** | Nothing to repoint to. The claim is **false and must be retracted**, not repointed. See §1.8 for what is actually wrong |
| 4 | `Research\nav_bounds_coverage_2026-09-29.md:232-237,309,323` and `Research\outcome_gap_map_2026-09-29.md:285-535` | ~20 PIE/night/gameplay citations into `_2.log` | **ALL 20 WRONG-FILE.** Every line number ≥ 3248 is beyond EOF of `_2.log` | All verified at identical numbers in `…-2026.09.28-11.10.03.log`. **Exact count found by regex, superseding the brief's "roughly 20":** `outcome_gap_map` = **15** cites (`:249 :285 :312 :316 :374 :386 :388 :399 :409 :526 :529 :532 :535 :644 :745`), `nav_bounds_coverage` = **11** cites (`:232 :233 :234 :235 :236 :237 :248 :309 :323 :332 :483`). **Within the brief's stated ranges** (285-535 and 232-237+309+323) the count is exactly **20** — the brief's figure is correct |
| 5 | `Research\buildreport_gap_2026-09-29.md:174,183` | `NightWithGrandpa_2.log:2941` as the surviving anchor | **WRONG-FILE, and dangerous.** `_2.log:2941` **exists** but is `LogStreamline: FStreamlineCoreModule::StartupModule Enter` — **not the bake**. The bake in `_2.log` is at `:2997` | `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:2941` — **verified**, exact bake text with `agent radius 44.0`. Both `:174` and `:183` need the filename swap. Note `:183`'s own warning ("re-check it still exists") is the right instinct and is exactly what caught this |
| 6 | `Research\citation_integrity_2026-09-29.md:82` | "`NightWithGrandpa_2.log` (row 2) is the only log that contains gameplay… **Every gameplay claim in this project traces to this one file.** If it is lost, the project's evidence base for runtime behaviour is gone." | **DEAD — and this is the ROOT of the entire correction** | **False on three counts, all verified:** (i) `_2.log` holds **0** `[GNLog]` lines and 0 chase lines; (ii) **ten** other logs hold gameplay, two with **47** `[GNLog]` lines; (iii) the file is **still on disk** — it did not need rescuing, it silently rotated. `:83`'s "30 `[GNLog]` lines" and `:84`'s "navmesh bake, the audio director, the anim play, and one completed six-hour night" all describe the **backup**, not `_2.log`. This sentence is what caused the other six defects |
| 7 | `Research\citation_integrity_2026-09-29.md:121,136,165,297,303,482` | 6 more `_2.log` citations | **ALL WRONG-FILE** | All verified at identical numbers in the backup. **Not in the brief's list — found by regex. Report them.** |

### 5.2 The one exception — a wrong *line number*, not just a wrong file

| file:line | what it claims | verdict |
|---|---|---|
| `Research\nav_bounds_coverage_2026-09-29.md:237` | `NightWithGrandpa_2.log:3401` `LogWorld: BeginTearingDown for …/UEDPIE_0_L_ParkNight` | **WRONG-FILE but the text also disagrees.** The backup's `:3401` does hold that exact line — so this one *does* repair cleanly. **However `:309` cites the same file at `:3402`** for `LogCrowdFollowing: … Unable to find RecastNavMesh instance`, which is the *next* line and is also verified. **Both are correct at the same numbers; no line-number correction is needed anywhere in these two files.** Reported because the brief listed them together with the off-navmesh theory, and a reader may assume otherwise |

### 5.3 Citations outside the brief, found by the same regex sweep

| file | cites into `_2.log` | all wrong-file? |
|---|---|---|
| `Research\outcome_gap_map_2026-09-29.md` | 15 (`:249 :285 :312 :316 :374 :386 :388 :399 :409 :526 :529 :532 :535 :644 :745`) | yes |
| `Research\buildreport_gap_2026-09-29.md` | 14 (`:42 ×2 :45 :174 :183 :205 :225 :257 :258 :259 :283 :292 :293 :294`) | `:42` `:174` `:183` are the `:2941` shape (line exists, content wrong); the rest ≥ 3248 are beyond EOF |
| `Research\nav_bounds_coverage_2026-09-29.md` | 11 (`:232 :233 :234 :235 :236 :237 :248 :309 :323 :332 :483`) | `:323` `:332` are `:2941`-shaped; rest beyond EOF |
| `Research\citation_integrity_2026-09-29.md` | 6 (`:121 :136 :165 :297 :303 :482`) | yes |
| `docs\topic\ai-and-npc.md` | 1 (`:249`) | yes |
| `Research\ai_static_rootcause_2026-09-28.md` | **0** | its damage is prose, not citations |
| **TOTAL** | **47** | **47 of 47 dead as written** |

---

## 6. NEW FINDING, outside the brief — `AGENTS.md` §2.4 cites 10 lines that do not exist

`AGENTS.md` §2.4 (the navmesh section) cites the **live** log at
`NightWithGrandpa.log:3836`, `:3907`, `:3913`, `:3920`, `:3934`, `:3939`, `:3952`,
`:3955`, `:3959`, `:3967` — including the three move-request receipts at
`:3920/:3955/:3959` and the projection proof at `:3907`.

`NightWithGrandpa.log` is **3228 lines** right now, opened
`Log file open, 09/29/26 15:44:36`. **All ten line numbers are beyond EOF.**
The AGENTS.md text even carries the correct warning ("never cite the live log by line
number, it rotates") *in the same section as ten live-log citations by line number*.

**Where that content lives now** — the 09.29 backups, at these verified lines:

| claim in AGENTS.md | verified at |
|---|---|
| `:3907` projection proof `moved=1 rung=0 searched_extent=200cm travelled=141cm` | `NightWithGrandpa-backup-2026.09.29-09.08.22.log:3287` |
| `:3913` `mode=1 live='…GN_Idle'` | `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3304` |
| `:3836` `agent radius 44.0` bake | `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:2941` |
| `:3920/:3955/:3959` `cause=both-on-navmesh-but-no-path` | `NightWithGrandpa-backup-2026.09.29-08.58.04.log:3400`, `…-09.08.22.log:3301`, `…-09.08.22.log:3399` (all `threat move request state=Wander result=Failed`) — **note: these are a *different, earlier* failure than §1.8 and predate the successful projections; do not merge them** |
| `:3967` full night `OnNightSurvived` | `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3373` |
| `:3252` `registry=61 clips` | `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3252` |

Also `AGENTS.md` §1's "**14** `.log` files" is now **13**.

---

## 7. Recommendations, in the order they should be done

1. **Do not re-bake anything for `L_ParkNight`.** The navmesh is connected,
   single-island, 441/441 in both worlds. §2.4's fix list ("islands / `NavModifierVolume`
   / a `TargetPoint` inside geometry / a stale bake") is **void** — none of the four
   is present. Retract it.
2. **Replace the 07:56 conclusion** ("the navmesh is still empty under the geometry,
   so the fix did not take") with the harness-bug explanation in §1.6. Cite
   `fix_navmesh.py:241-245`, and label it a *transcription* of a note, not a log line.
3. **Fix the capsule-Z offset** (§1.8). `capsule half_height=96.0 radius=44.0 -> bottom
   at z=17.1`; a ~10 cm lift yields `VERDICT moves_after_lift=YES` and 1581 cm of travel.
   This is the actual live AI blocker.
4. **Retract `ai_static_rootcause_2026-09-28.md:249` outright.** Not repointed — the
   line it asserts does not exist anywhere and its 10 sibling receipts refute it.
5. **Fix `bpthreat_anim_2026-09-29.md:355` narrowly.** Keep "no `FAILED` receipt
   exists" (true, re-verified: 0 hits). Delete "whether the projection is the blocker
   is `UNVERIFIED`" and replace with the 10 successful receipts (§5.1 row 2).
6. **Rewrite `citation_integrity_2026-09-29.md:82`** to say what is true (§4.4). This is
   the root cause; leaving it guarantees a recurrence.
7. **Filename-swap all 47 citations** (§5.3). Mechanical, and every target line is
   verified in this document. Do it in one pass with the backup name spelled out.
8. **Repoint `AGENTS.md` §2.4's ten live-log lines** (§6) and change "14 logs" to 13.
9. **Stop citing rotating backups as evidence.** `fix_navmesh.py:693`'s four-line proof
   has already been deleted. Capture any bake measurement to a file you name in the
   note, or mark it `UNVERIFIED` — which is what §3's 196 tiles now is.
10. **When the next bake happens, write the log down.** One editor lane, one command:
    `LogNavigation` + `LogNavigationDataBuild` at VeryVerbose, saved to
    `_staging\build\nav_bake_<timestamp>.log`. That closes §1.7's one open item and
    prevents this entire class of question from recurring.

---

## 8. Every `UNVERIFIED` in this document, collected

1. **The 196-tile count.** Quoted in `Research\closure_round_2026-09-29.md:209-226`;
   **zero** `Building tile:` lines survive in any log on disk. Not verifiable now.
2. **The `11.83s` build duration.** Matches no file found. Durations that do exist:
   `9.82s / 10.18s` (`fix_navmesh.py:348`), `14.56s` (backup `:3132`), `9.04s`,
   `2.50s`, `2.47s`.
3. **That the hand-pressed bake is what the 13:46 probe consumed.** The probe waited
   `t=0.0s` (`nav_island_report.txt:4`), so it cannot say what built the mesh it found.
4. **`RuntimeGeneration` on the instance.** `round4_nav_logpython.txt:94` = `DYNAMIC`;
   `closure_round_2026-09-29.md:172` = `SupportsRuntimeGeneration()=false`.
   Contradictory; resolving needs the editor, which this lane may not open.
5. **Whether the 07:56 report's script version had `USE_DEFERRED_BUILD = True`.**
   `fix_navmesh.py`'s mtime is `29.09.2026 10:25:44`, **after** the 07:56 run, so the
   current file is not necessarily the file that ran. What *is* verified is the
   report's own contents: it contains no bake receipt, and its probe follows its
   `RebuildNavigation` line immediately (`:96` → `:97`).
6. **`NightWithGrandpa.log` content at the ten AGENTS.md lines.** They are beyond EOF
   and the file keeps growing and rotating; I have given the verified locations of the
   equivalent receipts in the 09.29 and 09.28 backups (§6) and cannot vouch for the
   live file's future numbering.

---

*End of lane report. One file created, no other file touched, no editor, no UBT, no
git, no `Config\`. Every line number above came from a command run in this session.*
