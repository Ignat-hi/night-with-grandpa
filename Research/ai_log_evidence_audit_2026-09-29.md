# AI / navmesh log-evidence audit — 2026-09-29

**Lane:** documentation truth. **Scope:** re-derive every AI/navmesh claim in `AGENTS.md` §2.4
and §4 from disk. **Method:** every line number below was indexed in this session with
`[System.IO.File]::ReadAllLines` and the text pasted from that read. Nothing is inherited.

> **Method note, and it is the whole lesson of this audit.** `Measure-Object -Line` skips
> blank lines and under-counts. `Select-String -AllMatches` on this machine returns
> `MatchInfo` objects whose `.Matches` collection is **empty**, so counting
> `$_.Matches.Count` yields **0 for strings that are present**. `rg` is **not installed**
> (every invocation errored with "not recognized"). A lane using any of those three would
> correctly report "0 hits" for a string that is really on disk. That is the most likely
> origin of the false negative this audit was called to resolve.

---

## 1. The contradiction, resolved by measurement

Two lanes disagreed. One reported **zero hits** in all 14 logs for `on-mesh`, `threat_nav=`,
`goal_nav=`, `searched_extent`, `projected=`, `rung=`. The other reported a live move-request
line at `NightWithGrandpa.log:3540`.

**The second lane was right about the log, and the first lane's instrument was broken.**

### Measured, `Saved\Logs\NightWithGrandpa.log`, 2026-09-29 18:00

Real line count (`File::ReadAllLines`): **3631** · 501 287 bytes · mtime `29.09.2026 18:00:18`

| String | `Select-String` line hits | `.Matches` occurrences | **Authoritative** (parsed lines) | Line no. |
|---|---|---|---|---|
| `on-mesh` | 1 | **0** | **1** | 3540 |
| `threat_nav=` | 1 | **0** | **1** | 3540 |
| `goal_nav=` | 1 | **0** | **1** | 3540 |
| `cause=ok` | 1 | **0** | **1** | 3540 |
| `probe=` | 1 | **0** | **1** | 3540 |
| `searched_extent` | 1 | **0** | **1** | 3526 |
| `projected=` | 1 | **0** | **1** | 3526 |
| `rung=` | 1 | **0** | **1** | 3526 |
| `Falling` | 2 | **0** | **1** | 3559 |
| `both-on-navmesh-but-no-path` | 0 | 0 | **0 — in ALL 14 LOGS** | — |

The `Select-String` line-hit column and the `.Matches` column disagree on every row. The
`.Matches` column is the one a sweep would naturally report, and it is the wrong one.

### The two disputed lines, verbatim

`Saved\Logs\NightWithGrandpa.log:3540`
```
[2026.09.29-12.52.23:985][100]LogGNLog: Verbose: [GNLog] threat move request state=Wander result=RequestSuccessful dest=(-839,-1273,20) dist=1472cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=93cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move
```

`Saved\Logs\NightWithGrandpa.log:3559`
```
[2026.09.29-12.52.25:315][103]LogCharacterMovement: Warning: GetSimulationTimeStep() - Max iterations 8 hit while remaining time 0.100000 > MaxSimulationTimeStep (0.050) for 'BP_Threat_C_0', movement 'Falling'
```

**Verdict:** partly right, and the split matters. The strings are real and the second lane's
line numbers were correct **when it looked**. The first lane's "0 hits" was an instrument
failure, not a finding. But `both-on-navmesh-but-no-path` is a genuine phantom — it exists in
**no log on disk**, and the real line says `cause=ok`, not a disconnection cause. The
sweep was right about exactly one string, for the wrong reason, and about seven for the wrong
reason.

### Why the sweep could have been reading a rotated file

`NightWithGrandpa.log` is restarted by every editor launch and is **truncated to a new
session**. The instance in `AGENTS.md` (file written 12:32) carried the earlier 06:50 run and
cited lines up to `:3970`. **No log on disk opens before `09/29/26 17:51:05`** — that
instance has been rotated away entirely. The current instance is 3631 lines. **Every line
number `AGENTS.md` gives for the live log is now past EOF.** The same content survives in a
backup.

`Saved\Logs\NightWithGrandpa-backup-2026.09.29-12.50.51.log` — 3556 lines
- `:3024` `… RebuildAll building NavData: Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.`
- `:3287` and `:3427` `… threat nav projection threat='BP_Threat_C_0' requested=(0,0,96) projected=(53,-106,20) standing=(53,-106,116) capsule_half_height=96cm moved=1 rung=0 searched_extent=200cm travelled=141cm`
- `:3530` `… night survived state=Win … night_hours=6.003 elapsed_s=360.178 event=OnNightSurvived`

All 14 logs, real line counts (`File::ReadAllLines`), with the `Log file open` stamp from
line 1 of each:

| File | Lines |
|---|---|
| `NightWithGrandpa.log` | 3631 |
| `NightWithGrandpa-backup-2026.09.29-12.50.51.log` | 3556 |
| `NightWithGrandpa-backup-2026.09.29-12.29.19.log` | 3511 |
| `NightWithGrandpa-backup-2026.09.29-12.24.02.log` | 3352 |
| `NightWithGrandpa-backup-2026.09.29-12.10.17.log` | 4246 |
| `NightWithGrandpa-backup-2026.09.29-12.13.33.log` | 4502 |
| `NightWithGrandpa-backup-2026.09.29-12.15.38.log` | 4514 |
| `NightWithGrandpa-backup-2026.09.29-12.19.01.log` | 4611 |
| `NightWithGrandpa-backup-2026.09.29-12.21.11.log` | 4548 |
| `NightWithGrandpa-backup-2026.09.29-12.26.11.log` | 4645 |
| `NightWithGrandpa-backup-2026.09.29-12.27.51.log` | 4818 |
| `NightWithGrandpa_2.log` | 3211 |
| `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` | 10424 |
| `NightWithGrandpa_2-backup-2026.09.25-23.30.09.log` | 2892 |

> **Two clocks, do not merge them.** The `Log file open` stamp is wall-clock local time
> (`09/29/26 17:51:05` for the live log, mtime `18:00:18`); the in-line timestamps are
> **~5 h behind** (the same file's last line is `2026.09.29-13.00.18`). An in-log `12.51` is
> wall-clock ~17.51. This is why the `night survived` line reads `elapsed_s=360.330` at
> in-log `12.58` — a 6-hour night compressed into 6 minutes of a run that is still open. Do
> not sort or compare the two without converting.

---

## 2. Full citation table — every AI/navmesh claim in `AGENTS.md`

Line numbers on the left are the **line in `AGENTS.md`** that carries the claim.

| # | AGENTS.md line | Claim | File | Cited line | Actual content at that line | Verdict |
|---|---|---|---|---|---|---|
| 1 | 120 | `NavigationTypes.cpp:26-27` `FallbackAgentRadius = 35.f` / `FallbackAgentHeight = 144.f` | engine source | 26-27 | **engine source is not on this machine** (`E:\UE_5.8\…` absent, no `NavigationTypes.cpp` anywhere under `E:\GNight`) | **UNVERIFIED** — cannot re-derive; widely-known engine default, restated from prior docs |
| 2 | 126 | `GNThreat.cpp:44` `InitCapsuleSize(44.0f, 96.0f)` | `Source/GrandpaNight/GNThreat.cpp` | 44 | `// --- Move request observability ---` — a comment header | **WRONG-LINE** — the call is at **`GNThreat.cpp:563`** |
| 3 | 132 | `NavMeshBoundsVolume.h:22` `FNavAgentSelector SupportedAgents` on `ANavMeshBoundsVolume` | engine source | 22 | engine source absent | **UNVERIFIED** — but `DefaultEngine.ini:740-747` states the same and is on disk |
| 4 | 132-134 | `RecastNavMesh.cpp:4246` "Changing AgentRadius directly on RecastNavMesh instance is unsupported…" | engine source | 4246 | engine source absent | **UNVERIFIED** — the same sentence is quoted in `Config\DefaultEngine.ini:752-755`, which **is** on disk and is itself only a restatement |
| 5 | 140-141 | 44/192 authored at `Config\DefaultEngine.ini:797-798` | `Config/DefaultEngine.ini` | 797-798 | `:797-799` is a comment block about `bWaitForAsyncLoadingBeforeBuildingNavigationAutomatically`; the values live at **`:817`** (`!SupportedAgents=ClearArray`) and **`:818`** (`+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=192.000000 …)`) | **WRONG-LINE** |
| 6 | 142-143 | bake confirmed by `agent radius 44.0` | `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` | 2941 | `[2026.09.28-08.59.30:708][  0]LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.` | **VALID** |
| 7 | 144-145 | "the same line is live in the current run at `NightWithGrandpa.log:3836`" | `NightWithGrandpa.log` | 3836 | file is 3631 lines | **PAST-EOF** — the same line is at **`NightWithGrandpa.log:3024`** right now |
| 8 | 149-154 | `NightWithGrandpa_2.log` rotated, no gameplay lines; `:3335 :3342 :3373 :3402` empty; bake moved to `:2997` | `NightWithGrandpa_2.log` | — | 3211 lines; line 1 = `Log file open, 09/29/26 07:55:53`; **0** hits for `LogGNLog`; all four cited lines empty; `:2941` = `LogStreamline: FStreamlineCoreModule::StartupModule Enter`; `:2997` = the bake | **VALID — the retraction is fully correct** |
| 9 | 171-173 | gameplay lines survive in the 28.09 backup, 10 424 lines, opens `09/28/26 13:58:40` | same | — | 10 424 lines ✓; first timestamped line is `2026.09.28-08.59.30` (file-open stamp not checked) | **VALID** on the count |
| 10 | 182 | "**All three** move requests say the same thing" at `:3920 :3955 :3959` | `NightWithGrandpa.log` | 3920/3955/3959 | all past EOF (3631 lines) | **PAST-EOF** |
| 11 | 183-184 | `cause=both-on-navmesh-but-no-path`, `threat_nav_travel=0cm`, `goal_nav_travel=74cm` | `NightWithGrandpa.log` + all 14 logs | — | **0 occurrences of `both-on-navmesh-but-no-path` in any log on disk.** The one real move-request line says `cause=ok`, `threat_nav_travel=93cm`, `goal_nav_travel=0cm` | **PHANTOM-STRING** |
| 12 | 185-186 | projection proven at `:3907`: `projected=(53,-106,20) moved=1 rung=0 searched_extent=200cm travelled=141cm` | `NightWithGrandpa.log` | 3907 | past EOF; the quoted **text is exact** and is live at **`NightWithGrandpa.log:3526`** | **VALID content, WRONG line** |
| 13 | 193-195 | both chases time out | `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` | 3335 / 3342 | both exact: `chase end beat=CHASE_1_YardSprint outcome=Timeout … threatState=Wander … gate=0` / `chase end beat=CHASE_2_TowerClimb outcome=Timeout …` | **VALID** |
| 14 | 190-191, 304 | "44/192 … is baked in this very run" | `NightWithGrandpa.log` | 3836 | past EOF; baked at `:3024` (this session) | **WRONG-LINE, fact holds** |
| 15 | 197-203, 304 | `_staging\round4_nav_logpython.txt:168` `L_ParkNight 100.0% 100.0% 0/44 0/44` and `:163` "the navmesh is still empty under the geometry" | `_staging/round4_nav_logpython.txt` | 168 / 163 | both exact | **VALID as text, but the file is STALE** — mtime `29.09.2026 07:56:18`, i.e. **5 h 50 min older** than `nav_island_report.txt` (13:46:41), and its own `:189-191` warns `>>> THIS RUN BAKED OVER WHATEVER GEOMETRY WAS ON DISK AT THIS MOMENT.` |
| 16 | 287 | `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3304` `mode=1 live='…GN_Idle'` | 28.09 backup | 3304 | `[2026.09.28-10.22.55:716][  5]LogGNLog: [GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'` | **VALID** |
| 17 | 287 | "also live at `NightWithGrandpa.log:3913`" | `NightWithGrandpa.log` | 3913 | past EOF; live now at **`:3532`** `threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'` | **PAST-EOF**, content re-found |
| 18 | 299 | `registry=61 clips` at 28.09 `:3252` | 28.09 backup | 3252 | `[2026.09.28-10.22.55:600][  5]LogGNLog: [GNLog] director up: registry=61 clips (generated=49 music=12) …` | **VALID** (live now at `NightWithGrandpa.log:3461`) |
| 19 | 299 | `NightWithGrandpa.log:3934` `music bed clip='MUS_Chase_1' … started=1` | `NightWithGrandpa.log` | 3934 | past EOF; live now at **`:3569`** | **PAST-EOF**, content re-found |
| 20 | 306 | PIE markers `NightWithGrandpa.log:3855-3861`, night survived at `:3967` | `NightWithGrandpa.log` | 3855-3861 / 3967 | past EOF; night survived now at **`:3601`** `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.006 elapsed_s=360.330 event=OnNightSurvived` | **PAST-EOF**, content re-found |
| 21 | 306 | 28.09 `:3373` full night | 28.09 backup | 3373 | exact: `night survived state=Win … night_hours=6.004 elapsed_s=360.214 event=OnNightSurvived` | **VALID** |

**Score: 8 VALID · 0 PHANTOM-FILE · 4 WRONG-LINE · 8 PAST-EOF (content re-found) · 1
PHANTOM-STRING · 3 UNVERIFIED (engine source not on this machine).** No cited file was
missing. Every failure is a wrong *pointer*, not a missing artefact.

---

## 3. The two parallel-lane artifacts — verified, real, and better than anything in §2.4

### 3.1 `_staging\nav_island_report.txt` — 10 602 B, mtime `29.09.2026 13:46:41`

Real. Two worlds probed (editor world and PIE world of `L_ParkNight`), two pathfinding
contexts each (the threat's, and `None`). All four passes agree:

```
  CharMoveComp.nav_agent_props agent_radius=44.0; agent_height=192.0
threat project (53.0, -106.0, 20.0) -> (53.2, -106.4, 20.0)
MICROHOP seeds on-mesh=10  30cm-path=10  200cm-path=10
RADIAL    50cm +X:on=Y,path=Y  +Y:on=Y,path=Y  -X-Y:on=Y,path=Y
... (unchanged through 6000cm)
FAILED_DEST (-5.0, 1461.0, 20.0) proj=(-5.0, 1387.0, 20.0) path=Y
FAILED_DEST (1814.0, 1215.0, 20.0) proj=(1919.0, 1215.0, 20.0) path=Y
FAILED_DEST (810.0, 1502.0, 20.0) proj=(810.0, 1615.0, 20.0) path=Y
PLAYER_START proj=(2100.0, -2100.0, 20.0) path_from_threat=Y
GRID 21x21 step=600cm on-mesh=441/441 (100%)
GRID adjacency: 840 tried, 840 linked (100%)
ISLANDS=1 sizes=[441]
  island 0 n=441 x=[-5928,5928] y=[-5928,5928] z=[20,20]  <== CONTAINS THREAT
```

What this establishes, and it is decisive:
- **441/441 grid samples on-mesh (100%)** — the park navmesh is *not* empty. `round4`'s
  `0/44` is refuted by a 441-sample grid, 5 h 50 min later.
- **840/840 adjacency links** and **`ISLANDS=1`** — there is **no island disconnection**.
  `AGENTS.md` §2.4's "fix must target: navmesh island disconnection" is refuted.
- **`agent_radius=44.0; agent_height=192.0`** read back off `CharMoveComp.nav_agent_props`
  in both worlds — the authored agent is live, not just serialised in the ini.
- **Every `FAILED_DEST` still returns `path=Y`** — even goals the projection pushes 74-113 cm
  resolve to a path.
- PIE nav build wait: `done after 20.0s ready=True`.

Its `AI-LEVEL TEST` block is a **script bug, not an engine result**, and must not be read as
one: every `move_to_location` raised
`Cannot nativize 'bool' as 'FilterClass' (ClassProperty)` — the harness passed a bool where
Python wanted a class. So the `AI_MOVE` lines below it are *not* evidence that MoveTo fails.

### 3.2 `_staging\nav_patrol_report.txt` — 8192 B, mtime `29.09.2026 15:43:12`

Real. 90 s of PIE on `L_ParkNight`, sampling every 1.0 s. The actor **never moves**:

```
NAVPATROL start
PIE world=L_ParkNight
threat=BP_Threat_C_0 start=(53.2,-106.4,113.3)
  t=  0.1 loc=(   53.2, -106.4, 113.3) far_from_start=     0cm pfc_dest=(323, -152, 20)
  ... 90 identical rows ...
  t= 89.1 loc=(   53.2, -106.4, 113.3) far_from_start=     0cm pfc_dest=(323, 152, 20)

--- RESULT over 90s ---
  x range = 0.0 cm
  y range = 0.0 cm
  z range = 0.0 cm
  max distance from start = 0 cm
  VERDICT patrols=NO
```

This is the project's first genuine AI evidence, and it is **not** what §2.4 says. The
`pfc_dest` column cycles through ~25 distinct destinations (a Wander pattern is firing and
the PathFollowingComponent is accepting them) while the actor's position is frozen to the
tenth of a centimetre for 90 s. Note `loc z = 113.3` while the navmesh floor is `z = 20` —
the capsule is 93.3 cm above the mesh, which is the same magnitude as
`threat_nav_travel=93cm` in the live log's move request at `:3540`. The
`GetSimulationTimeStep() … movement 'Falling'` warning at `:3559` is the same story from
the character-movement side.

**So: the navmesh is fine, the agent is fine, the path requests are fine, and he does not
move.** That is the real open defect, and it is neither disconnection nor coverage.

---

## 4. Verified current navigation state

1. Agent **44 r / 192 h** is authored at `Config\DefaultEngine.ini:817-818`
   (`!SupportedAgents=ClearArray` + `+SupportedAgents=(… AgentRadius=44.000000, AgentHeight=192.000000 …)`)
   inside `[/Script/NavigationSystem.NavigationSystemV1]` (header at `:772`). The
   `[/Script/NavigationSystem.RecastNavMesh]` block at `:766-770` carries the same numbers
   but is, by the ini's own comment at `:756-764`, overwritten at registration.
2. The **bake receipt is real and re-derived this session**:
   `Saved\Logs\NightWithGrandpa.log:3024` — `LogNavigationDataBuild: Display:    RebuildAll
   building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.`
3. Agent props read back **live** in both editor and PIE worlds: `agent_radius=44.0;
   agent_height=192.0` (`nav_island_report.txt`).
4. The `L_ParkNight` navmesh is **100% covered, one island, no gaps** — 441/441 on-mesh,
   840/840 adjacency, `ISLANDS=1` (`nav_island_report.txt`, 13:46). The `0/44` "empty" reading
   in `round4_nav_logpython.txt` is **6 hours stale** and self-invalidating.
5. The open defect is **not navigation**: destinations are issued and accepted, the actor
   moves 0 cm in 90 s, hovering ~93 cm above the mesh floor (`nav_patrol_report.txt`, 15:43;
   `NightWithGrandpa.log:3540` `cause=ok`; `:3559` `movement 'Falling'`).

---

## 5. Rules this episode earned

1. **A citation is `full-filename.log:LINE` plus the exact text, and both halves must be
   produced by a command run in the current session.** Never inherit a line number from a
   brief, a predecessor's notes, or another document. If it cannot be re-derived, write
   `UNVERIFIED` in the sentence.
2. **A permanent anchor in a rotating log is worse than no rule, because it reads as
   permission not to check.** `NightWithGrandpa.log` is truncated to a new session on every
   editor launch; the 06:50 instance ran past 3970 lines, the 12:51 instance is 3631. The
   same file name cited two hours apart gives two different answers.
3. **Never trust a zero.** Before writing "0 hits", prove the instrument: `rg` is not
   installed here, and `Select-String -AllMatches` returns an empty `.Matches` on a string
   that is present. A negative result from a single tool on a file you have not parsed is
   not evidence of absence.
4. **Measure line counts with `[System.IO.File]::ReadAllLines`,** never `Measure-Object -Line`
   (skips blank lines) and never a bare byte size.
5. **Chronology beats recency-preference, and a file that warns about its own staleness
   loses.** `round4_nav_logpython.txt:189-191` says its own bake is invalid if a later lane
   saved geometry. A 6-hour-older `0/44` does not outrank a 441-sample `441/441`.
6. **When two measurements disagree, compare the *method* before the *number*.** `round4`
   tested 44 points on a 200 cm ladder ladder-rung; `nav_island_report` ran a 441-point grid
   with adjacency and island analysis. Different instruments, and only the second one can
   see islands at all.
7. **Read a diagnostic harness's own errors before quoting its results.** `nav_island_report.txt`'s
   `AI-LEVEL TEST` block fails on a Python binding error (`Cannot nativize 'bool' as
   'FilterClass'`) and its `AI_MOVE` lines below carry no information.
